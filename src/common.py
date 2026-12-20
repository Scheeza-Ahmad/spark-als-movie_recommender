"""Code shared by the training and recommendation scripts."""

from __future__ import annotations

import logging

from pyspark.ml.recommendation import ALS
from pyspark.sql import DataFrame, SparkSession

HDFS_ROOT = "hdfs://master:9000"
RATINGS_PATH = f"{HDFS_ROOT}/movielens/ratings.csv"
MOVIES_PATH = f"{HDFS_ROOT}/movielens/movies.csv"
MODEL_PATH = f"{HDFS_ROOT}/models/als_best"
CHECKPOINT_DIR = f"{HDFS_ROOT}/tmp/als_checkpoints"


def setup_logging() -> None:
    """Show this project's messages and hide py4j's internal ones."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("py4j").setLevel(logging.WARNING)


def create_spark(app_name: str, checkpoint_dir: str) -> SparkSession:
    """Start Spark. The master address comes from spark-submit, not from here."""
    spark = SparkSession.builder.appName(app_name).getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    spark.sparkContext.setCheckpointDir(checkpoint_dir)
    return spark


def load_ratings(spark: SparkSession, path: str) -> DataFrame:
    """Read ratings.csv. The timestamp is not needed for ALS."""
    schema = "userId INT, movieId INT, rating FLOAT, timestamp LONG"
    return spark.read.csv(path, header=True, schema=schema).select("userId", "movieId", "rating")


def load_movies(spark: SparkSession, path: str) -> DataFrame:
    """Read movies.csv. Titles can contain commas and quotes."""
    return spark.read.csv(path, header=True, schema="movieId INT, title STRING, genres STRING", escape='"')


def build_als(rank: int, reg_param: float, max_iter: int, seed: int) -> ALS:
    """Configure ALS the same way for training and for new users."""
    return ALS(
        userCol="userId",
        itemCol="movieId",
        ratingCol="rating",
        rank=rank,
        regParam=reg_param,
        maxIter=max_iter,
        seed=seed,
        nonnegative=True,
        # Drop predictions for users or movies that were not in the training data.
        coldStartStrategy="drop",
        # Cut the growing chain of steps every few iterations.
        checkpointInterval=5,
    )
