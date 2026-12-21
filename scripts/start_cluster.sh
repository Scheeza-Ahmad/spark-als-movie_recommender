#!/usr/bin/env bash
# Start HDFS and the Spark cluster from the master, then show the status.
# The workers must be switched on and reachable over SSH without a
# password (scripts/setup_ssh.sh).
#
# Run it on the master as the 'hadoop' user.
# Usage: bash scripts/start_cluster.sh

set -euo pipefail

project_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
: "${HADOOP_HOME:?not set. Run scripts/install_software.sh, then open a new terminal}"
: "${SPARK_HOME:?not set. Run scripts/install_software.sh, then open a new terminal}"

if [ "$(hostname)" != master ]; then
    echo "ERROR: run this on the master. This laptop is '$(hostname)'." >&2
    exit 1
fi

namenode_dir=$(hdfs getconf -confKey dfs.namenode.name.dir 2>/dev/null)
if [ ! -f "${namenode_dir#file://}/current/VERSION" ]; then
    echo "ERROR: HDFS has not been formatted yet. Run this once, on the master only:" >&2
    echo "  hdfs namenode -format -nonInteractive" >&2
    exit 1
fi

echo "==> Starting HDFS (NameNode on master, DataNodes on the workers)"
"$HADOOP_HOME/sbin/start-dfs.sh"

echo "==> Starting the Spark Master and Workers"
"$SPARK_HOME/sbin/start-master.sh"
"$SPARK_HOME/sbin/start-workers.sh"

echo "==> Waiting 15 seconds for the workers to register"
sleep 15
bash "$project_dir/scripts/cluster_status.sh"

echo
echo "Web pages: HDFS http://master:9870   Spark http://master:8080"
