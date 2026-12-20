"""Train the ALS model, choose the best settings and save it.

The ratings are split into three parts:
    70% training    - the model learns from these
    10% validation  - used to choose the best rank and regParam
    20% test        - used once, at the end, for the reported RMSE

Example:
    spark-submit --master spark://master:7077 src/train_als.py
"""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import time
from pathlib import Path

from pyspark.ml.evaluation import RegressionEvaluator
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

import common

log = logging.getLogger("train_als")


def rmse(predictions: DataFrame) -> float:
    """Root mean squared error: the typical size of a prediction mistake."""
    return RegressionEvaluator(metricName="rmse", labelCol="rating", predictionCol="prediction").evaluate(predictions)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ratings", default=common.RATINGS_PATH, help="path of ratings.csv")
    parser.add_argument("--model-out", default=common.MODEL_PATH, help="where to save the model")
    parser.add_argument("--checkpoint-dir", default=common.CHECKPOINT_DIR)
    parser.add_argument("--ranks", type=int, nargs="+", default=[10, 20], help="ranks to try")
    parser.add_argument("--reg-params", type=float, nargs="+", default=[0.05, 0.1], help="regParam values to try")
    parser.add_argument("--max-iter", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--metrics-out", type=Path, default=Path("results/metrics.json"), help="local results file")
    return parser.parse_args()


def main() -> None:
    common.setup_logging()
    args = parse_args()
    spark = common.create_spark("train-als", args.checkpoint_dir)

    try:
        ratings = common.load_ratings(spark, args.ratings).cache()
        total = ratings.count()
        log.info("Loaded %s ratings", f"{total:,}")

        train, validation, test = (
            part.cache() for part in ratings.randomSplit([0.7, 0.1, 0.2], seed=args.seed)
        )

        trials = []
        for rank, reg_param in itertools.product(args.ranks, args.reg_params):
            started = time.perf_counter()
            model = common.build_als(rank, reg_param, args.max_iter, args.seed).fit(train)
            score = rmse(model.transform(validation))
            seconds = time.perf_counter() - started
            trials.append({"rank": rank, "reg_param": reg_param, "validation_rmse": score, "seconds": seconds})
            log.info("rank=%d regParam=%g -> validation RMSE %.4f (%.0f s)", rank, reg_param, score, seconds)

        best = min(trials, key=lambda trial: trial["validation_rmse"])
        log.info("Best settings: rank=%d regParam=%g", best["rank"], best["reg_param"])

        # Retrain with the best settings on all the data except the test part.
        train_all = train.union(validation)
        started = time.perf_counter()
        model = common.build_als(best["rank"], best["reg_param"], args.max_iter, args.seed).fit(train_all)
        final_seconds = time.perf_counter() - started
        test_rmse = rmse(model.transform(test))

        # A model is only useful if it beats guessing the average rating every time.
        average = train_all.agg(F.avg("rating")).first()[0]
        baseline_rmse = rmse(test.withColumn("prediction", F.lit(average)))

        model.write().overwrite().save(args.model_out)

        metrics = {
            "ratings": total,
            "rank": best["rank"],
            "reg_param": best["reg_param"],
            "max_iter": args.max_iter,
            "test_rmse": test_rmse,
            "baseline_rmse": baseline_rmse,
            "final_training_seconds": final_seconds,
            "spark_master": spark.sparkContext.master,
            "trials": trials,
        }
        args.metrics_out.parent.mkdir(parents=True, exist_ok=True)
        args.metrics_out.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

        log.info("Test RMSE: %.4f (always guessing the average: %.4f)", test_rmse, baseline_rmse)
        log.info("Final training took %.0f s", final_seconds)
        log.info("Model saved to %s", args.model_out)
        log.info("Results saved to %s", args.metrics_out)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
