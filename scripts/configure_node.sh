#!/usr/bin/env bash
# Copy this project's Hadoop and Spark settings into the installed software
# and create the data folders. Run it on every laptop as the 'hadoop' user,
# after scripts/install_software.sh. No sudo needed.
#
# Safe to run again, for example after changing a file in config/.
# Hadoop's original files are kept once as <name>.orig.
#
# Usage: bash scripts/configure_node.sh

set -euo pipefail

project_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
HADOOP_CONF=/opt/hadoop/etc/hadoop
SPARK_CONF=/opt/spark/conf

die() { echo "ERROR: $1" >&2; exit 1; }

[ -d "$HADOOP_CONF" ] || die "$HADOOP_CONF not found. Run scripts/install_software.sh first."
[ -d "$SPARK_CONF" ] || die "$SPARK_CONF not found. Run scripts/install_software.sh first."
[ -w "$HADOOP_CONF" ] || die "$HADOOP_CONF is not writable by $(id -un). Run: sudo chown -R $(id -un): /opt/hadoop"

# copy_config <source file> <target folder>
copy_config() {
    local source=$1 target="$2/$(basename "$1")"
    if [ -f "$target" ] && [ ! -f "$target.orig" ]; then
        cp "$target" "$target.orig"
    fi
    cp "$source" "$target"
    echo "  $target"
}

echo "Copying settings:"
for file in core-site.xml hdfs-site.xml hadoop-env.sh workers; do
    copy_config "$project_dir/config/hadoop/$file" "$HADOOP_CONF"
done
for file in spark-env.sh spark-defaults.conf workers; do
    copy_config "$project_dir/config/spark/$file" "$SPARK_CONF"
done
chmod +x "$SPARK_CONF/spark-env.sh"

echo "Creating data folders:"
for dir in "$HOME/hadoop_data" "$HOME/spark-events"; do
    mkdir -p "$dir"
    echo "  $dir"
done

# Hadoop and Spark bind to the address of this laptop's name. If the name
# points to 127.x.x.x, the other laptops cannot connect.
address=$(getent ahostsv4 "$(hostname)" | awk 'NR == 1 {print $1}')
case "$address" in
    "") echo "WARNING: $(hostname) is not in /etc/hosts. See docs/MANUAL.md, section 2.5." ;;
    127.*) echo "WARNING: $(hostname) points to $address. Remove that line from /etc/hosts (docs/MANUAL.md, section 2.5)." ;;
    *) echo "This laptop is $(hostname) at $address" ;;
esac

echo "Done."
