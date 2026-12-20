"""Recommend movies to a new user from a CSV file of favorite movies.

A trained ALS model knows nothing about a person who was not in its training
data (the cold start problem). This script adds the new person's ratings to the
dataset, trains the model again and predicts ratings for movies they have not
rated.

Example:
    spark-submit --master spark://master:7077 src/recommend_new_user.py \
        --favorites input/my_favorites.csv
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

import common
from title_matcher import Movie, TitleMatcher

log = logging.getLogger("recommend")

RECOMMENDED_MINIMUM = 5


class FavoritesError(Exception):
    """The favorites file cannot be used."""


def read_favorites(path: Path) -> list[tuple[str, float]]:
    """Read (title, rating) pairs and skip rows that are not valid."""
    try:
        # utf-8-sig also accepts files saved by Excel.
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, skipinitialspace=True)
            if not {"movie_title", "rating"} <= set(reader.fieldnames or []):
                raise FavoritesError(f"The first line of {path} must be: movie_title,rating")
            rows = list(reader)
    except FileNotFoundError:
        raise FavoritesError(f"{path} not found") from None
    except UnicodeDecodeError:
        raise FavoritesError(f"{path} is not a UTF-8 text file. Save it again as 'CSV UTF-8'.") from None

    favorites = []
    for number, row in enumerate(rows, start=1):
        title = (row["movie_title"] or "").strip()
        if None in row:
            log.warning('Skipped row %d: put titles that contain a comma in "quotes"', number)
            continue
        try:
            rating = float(row["rating"])
        except (TypeError, ValueError):
            rating = 0.0
        if not title or not 1 <= rating <= 5:
            log.warning("Skipped row %d (%s): it needs a title and a rating from 1 to 5", number, title or "no title")
            continue
        favorites.append((title, rating))
    return favorites


def match_favorites(favorites: list[tuple[str, float]], matcher: TitleMatcher) -> dict[int, tuple[Movie, float]]:
    """Turn typed titles into MovieLens movies."""
    matched: dict[int, tuple[Movie, float]] = {}
    for title, rating in favorites:
        movies = matcher.find(title)
        if not movies:
            similar = matcher.suggest(title)
            hint = f" Did you mean: {'; '.join(similar)}?" if similar else ""
            log.warning('Not found: "%s".%s', title, hint)
            continue
        movie = movies[0]
        others = f" (also possible: {'; '.join(m.title for m in movies[1:4])})" if len(movies) > 1 else ""
        log.info('"%s" -> %s%s', title, movie.title, others)
        if movie.movie_id in matched:
            log.warning("%s is listed twice. Using the last rating.", movie.title)
        matched[movie.movie_id] = (movie, rating)
    return matched


def new_ratings(spark: SparkSession, user_id: int, matched: dict[int, tuple[Movie, float]]) -> DataFrame:
    """Build the new user's rows in SQL, so no Python has to run on the workers."""
    rows = ", ".join(f"({user_id}, {movie_id}, {rating})" for movie_id, (_, rating) in matched.items())
    return spark.sql(
        "SELECT CAST(u AS INT) AS userId, CAST(m AS INT) AS movieId, CAST(r AS FLOAT) AS rating "
        f"FROM VALUES {rows} AS t(u, m, r)"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--favorites", type=Path, required=True, help="CSV file with movie_title,rating")
    parser.add_argument("--ratings", default=common.RATINGS_PATH, help="path of ratings.csv")
    parser.add_argument("--movies", default=common.MOVIES_PATH, help="path of movies.csv")
    parser.add_argument("--checkpoint-dir", default=common.CHECKPOINT_DIR)
    parser.add_argument("--user-id", type=int, default=99999, help="an ID no MovieLens user has")
    parser.add_argument("--top", type=int, default=10, help="how many movies to recommend")
    parser.add_argument("--min-ratings", type=int, default=50, help="ignore movies with fewer ratings than this")
    parser.add_argument("--rank", type=int, default=20)
    parser.add_argument("--reg-param", type=float, default=0.05)
    parser.add_argument("--max-iter", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> int:
    common.setup_logging()
    args = parse_args()

    # Check the file before starting Spark, so mistakes show up at once.
    try:
        favorites = read_favorites(args.favorites)
        if not favorites:
            raise FavoritesError(f"{args.favorites} has no valid rows")
    except FavoritesError as error:
        log.error("%s", error)
        return 1

    spark = common.create_spark("recommend-new-user", args.checkpoint_dir)
    try:
        ratings = common.load_ratings(spark, args.ratings).cache()
        if ratings.where(F.col("userId") == args.user_id).head(1):
            log.error("User ID %d already exists. Choose another one with --user-id.", args.user_id)
            return 1

        counts = ratings.groupBy("movieId").agg(F.count("*").alias("rating_count"))
        movies = common.load_movies(spark, args.movies).join(counts, "movieId").cache()
        matcher = TitleMatcher([Movie(*row) for row in movies.collect()])

        matched = match_favorites(favorites, matcher)
        if not matched:
            log.error("None of the titles were found. MovieLens 1M only has movies up to the year 2000.")
            return 1
        if len(matched) < RECOMMENDED_MINIMUM:
            log.warning("Only %d movies matched. Add more for better recommendations.", len(matched))

        log.info("Training with the new user's ratings included")
        model = common.build_als(args.rank, args.reg_param, args.max_iter, args.seed).fit(
            ratings.union(new_ratings(spark, args.user_id, matched))
        )

        candidates = movies.where(
            (F.col("rating_count") >= args.min_ratings) & ~F.col("movieId").isin(list(matched))
        ).withColumn("userId", F.lit(args.user_id))
        top = model.transform(candidates).orderBy(F.desc("prediction")).limit(args.top).collect()

        print(f"\nTop {len(top)} recommendations\n")
        print(f"{'#':>2}  {'Score':>5}  {'Movie':<50}  Genres")
        for position, row in enumerate(top, start=1):
            print(f"{position:>2}  {row['prediction']:>5.2f}  {row['title'][:50]:<50}  {row['genres'].replace('|', ', ')}")
        print()
        return 0
    finally:
        spark.stop()


if __name__ == "__main__":
    sys.exit(main())
