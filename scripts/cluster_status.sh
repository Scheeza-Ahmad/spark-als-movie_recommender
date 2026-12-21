#!/usr/bin/env bash
# Show which Hadoop and Spark processes run on each node, and how many
# DataNodes and Spark Workers the master can see. Read-only.
#
# Run it on the master as the 'hadoop' user.
# Usage: bash scripts/cluster_status.sh [hostnames]
#        (default: master plus the names in /opt/hadoop/etc/hadoop/workers)

set -u

if [ "$#" -gt 0 ]; then
    hosts=("$@")
else
    mapfile -t hosts < <( { echo master; grep -v '^\s*#' /opt/hadoop/etc/hadoop/workers; } | awk 'NF && !seen[$1]++ {print $1}')
fi

echo "Java processes on each node:"
for host in "${hosts[@]}"; do
    if processes=$(ssh -o BatchMode=yes -o ConnectTimeout=5 "$host" "jps | grep -v Jps | awk '{print \$2}' | sort | tr '\n' ' '" 2>/dev/null); then
        printf '  %-8s %s\n' "$host" "${processes:-(none)}"
    else
        printf '  %-8s %s\n' "$host" "cannot connect over SSH"
    fi
done

echo
live=$(hdfs dfsadmin -report 2>/dev/null | grep -m1 -o 'Live datanodes ([0-9]*)' || true)
echo "HDFS:  ${live:-NameNode is not answering}"

workers=$(wget -q -T 5 -O - http://master:8080/json/ 2>/dev/null | grep -o '"aliveworkers" *: *[0-9]*' | grep -o '[0-9]*$' || true)
echo "Spark: ${workers:-Master is not answering}${workers:+ alive worker(s)}"
