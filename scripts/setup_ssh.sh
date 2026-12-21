#!/usr/bin/env bash
# Let the master log in to every node over SSH without a password.
# Hadoop and Spark need this to start the DataNodes and Workers.
#
# Run it on the master as the 'hadoop' user. It asks for each laptop's
# password once (the 'hadoop' user's password on that laptop).
#
# Usage: bash scripts/setup_ssh.sh master worker1 worker2

set -euo pipefail

if [ "$#" -lt 1 ]; then
    echo "Usage: bash $0 <hostname> [more hostnames]" >&2
    echo "Example: bash $0 master worker1 worker2" >&2
    exit 2
fi

key="$HOME/.ssh/id_ed25519"
if [ -f "$key" ]; then
    echo "Using the existing key $key"
else
    echo "Creating an SSH key in $key"
    mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
    ssh-keygen -t ed25519 -N "" -f "$key" -q
fi

for host in "$@"; do
    echo
    echo "==> $host"
    # accept-new trusts a laptop the first time and refuses if its key later changes
    if ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new "hadoop@$host" true 2>/dev/null; then
        echo "Already works without a password"
        continue
    fi
    echo "Enter the password of the 'hadoop' user on $host:"
    ssh-copy-id -i "$key.pub" -o StrictHostKeyChecking=accept-new "hadoop@$host"
done

echo
echo "Checking:"
failures=0
for host in "$@"; do
    if name=$(ssh -o BatchMode=yes -o ConnectTimeout=5 "hadoop@$host" hostname 2>/dev/null); then
        echo "[ OK ] ssh $host -> $name"
    else
        echo "[FAIL] ssh $host still asks for a password or does not answer"
        failures=$((failures + 1))
    fi
done
exit $((failures > 0))
