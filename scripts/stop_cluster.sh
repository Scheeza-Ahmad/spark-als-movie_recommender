#!/usr/bin/env bash
# Stop the Spark cluster and HDFS from the master. The data in HDFS stays
# on the laptops and is there again after the next start.
#
# Run it on the master as the 'hadoop' user.
# Usage: bash scripts/stop_cluster.sh

set -uo pipefail

: "${HADOOP_HOME:?not set. Run scripts/install_software.sh, then open a new terminal}"
: "${SPARK_HOME:?not set. Run scripts/install_software.sh, then open a new terminal}"

echo "==> Stopping the Spark Workers and Master"
"$SPARK_HOME/sbin/stop-workers.sh"
"$SPARK_HOME/sbin/stop-master.sh"

echo "==> Stopping HDFS"
"$HADOOP_HOME/sbin/stop-dfs.sh"

echo "Done."
