#!/usr/bin/env bash
# Check that this laptop can reach every node of the cluster by name.
# Read-only: it changes nothing on the system.
#
# Usage: bash scripts/check_network.sh master worker1 worker2

set -u

if [ "$#" -lt 2 ]; then
    echo "Usage: bash $0 <hostname> <hostname> [more hostnames]" >&2
    echo "Example: bash $0 master worker1 worker2" >&2
    exit 2
fi

if ! command -v ping >/dev/null; then
    echo "ping is not installed. Run: sudo apt install -y iputils-ping" >&2
    exit 2
fi

failures=0
pass() { echo "[ OK ] $1"; }
fail() { echo "[FAIL] $1"; echo "       Fix: $2"; failures=$((failures + 1)); }

this_host=$(hostname)
this_host_listed=no
seen_ips=" "

for host in "$@"; do
    [ "$host" = "$this_host" ] && this_host_listed=yes
done

if [ "$this_host_listed" = yes ]; then
    pass "This laptop's hostname is '$this_host'"
else
    fail "This laptop's hostname is '$this_host', which is not in the list: $*" \
         "set the right name with: sudo hostnamectl set-hostname <name>"
fi

for host in "$@"; do
    ips=$(getent ahostsv4 "$host" | awk '{print $1}' | sort -u)

    if [ -z "$ips" ]; then
        fail "$host has no IP address" "add $host to /etc/hosts on this laptop"
        continue
    fi

    if echo "$ips" | grep -q '^127\.'; then
        fail "$host points to this laptop's loopback address ($(echo $ips))" \
             "delete the 127.0.1.1 line from /etc/hosts"
        continue
    fi

    ip=$(echo "$ips" | head -n 1)

    case "$seen_ips" in
        *" $ip "*)
            fail "$host uses $ip, which another node already uses" \
                 "give every laptop its own IP address in /etc/hosts"
            continue ;;
    esac
    seen_ips="$seen_ips$ip "

    if [ "$host" = "$this_host" ] && ! hostname -I | tr ' ' '\n' | grep -qxF "$ip"; then
        fail "/etc/hosts says $host is $ip, but this laptop's address is $(hostname -I)" \
             "correct the $host line in /etc/hosts on every laptop"
        continue
    fi

    if ping -c 2 -W 2 "$host" >/dev/null 2>&1; then
        pass "$host ($ip) answers"
    else
        fail "$host ($ip) does not answer" \
             "check that it is switched on, on the same network, and that its IP has not changed"
    fi
done

echo
if [ "$failures" -eq 0 ]; then
    echo "All checks passed on $this_host."
else
    echo "$failures check(s) failed on $this_host."
    exit 1
fi
