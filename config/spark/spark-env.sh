#!/usr/bin/env bash
# Spark environment. Same file on every laptop.
# scripts/configure_node.sh copies it to /opt/spark/conf/.

export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64

# The laptop that runs the Spark Master. Workers connect to master:7077.
export SPARK_MASTER_HOST=master

# Lets Spark read hdfs://master:9000/... paths
export HADOOP_CONF_DIR=/opt/hadoop/etc/hadoop

# Same Python on the master and the workers
export PYSPARK_PYTHON=python3

# Each Worker offers all its CPU cores and its RAM minus 1 GB (Spark's
# defaults), so a laptop with a bigger VM simply runs more executors.
