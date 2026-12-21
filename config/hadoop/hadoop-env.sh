# Hadoop environment. Same file on every laptop.
# scripts/configure_node.sh copies it to /opt/hadoop/etc/hadoop/.
#
# Hadoop starts the DataNodes over SSH, where the login settings are not
# read, so Java must be named here.
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
export HADOOP_HOME=/opt/hadoop
export HADOOP_LOG_DIR=${HADOOP_HOME}/logs

# If pdsh is installed, Hadoop uses it to start nodes; make it use SSH
export PDSH_RCMD_TYPE=ssh

# Kept from Hadoop's own hadoop-env.sh
export HADOOP_OS_TYPE=${HADOOP_OS_TYPE:-$(uname -s)}
