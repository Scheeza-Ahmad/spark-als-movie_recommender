#!/usr/bin/env bash
# Recommend movies from a favorites file.
#
# Usage: ./run_recommend.sh input/my_favorites.csv [extra options]
#
# Set SPARK_MASTER to use another cluster, for example:
#   SPARK_MASTER='local[*]' ./run_recommend.sh input/my_favorites.csv

set -euo pipefail

if [ "$#" -lt 1 ]; then
    echo "Usage: $0 <favorites.csv> [extra options]" >&2
    exit 2
fi

favorites=$1
shift
project_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

exec spark-submit \
    --master "${SPARK_MASTER:-spark://master:7077}" \
    "$project_dir/src/recommend_new_user.py" \
    --favorites "$favorites" "$@"
