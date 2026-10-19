#!/bin/busybox sh
# Ordinary tracefs PID membership, including automatic fork/exit updates.
set -eu
root=/sys/kernel/tracing
mkdir -p "$root"
if [ ! -d "$root/events" ]; then mount -t tracefs tracefs "$root"; fi
instance=$root/instances/rt-pid-fork
mkdir "$instance"
fifo=/tmp/rt-pid-fork-fifo
child=
cleanup() {
    if [ -n "$child" ]; then kill "$child" 2>/dev/null || true; wait "$child" 2>/dev/null || true; fi
    printf '0\n' > "$instance/options/event-fork"
    printf '\n' > "$instance/set_event_pid"
    rm -f "$fifo"
    rmdir "$instance"
}
trap cleanup EXIT HUP INT TERM
mkfifo "$fifo"
printf '1\n' > "$instance/options/event-fork"
printf '%s\n' "$$" > "$instance/set_event_pid"
round=0
while [ "$round" -lt 16 ]; do
    /bin/busybox sh -c 'read -r value < "$1"; test "$value" = go' sh "$fifo" &
    child=$!
    # Builtins keep this read free of extra observer children in the PID set.
    count=0
    parent_seen=0
    child_seen=0
    while read -r pid; do
        if [ "$pid" = "$$" ]; then parent_seen=1;
        elif [ "$pid" = "$child" ]; then child_seen=1;
        fi
        count=$((count + 1))
    done < "$instance/set_event_pid"
    test "$parent_seen" -eq 1
    test "$child_seen" -eq 1
    printf 'go\n' > "$fifo"
    wait "$child"
    retired=$child
    child=
    # Tracefs removes this PID at sched_process_free, after RCU retirement.
    # wait alone does not establish that boundary. Poll the actual membership;
    # sleep's own children may also appear and are not the selected child.
    attempt=0
    while :; do
        parent_seen=0
        child_seen=0
        while read -r pid; do
            if [ "$pid" = "$$" ]; then parent_seen=1; fi
            if [ "$pid" = "$retired" ]; then child_seen=1; fi
        done < "$instance/set_event_pid"
        test "$parent_seen" -eq 1
        if [ "$child_seen" -eq 0 ]; then break; fi
        attempt=$((attempt + 1))
        test "$attempt" -lt 500
        /bin/busybox sleep 0.02
    done
    printf 'pid-filter,%s,2,1\n' "$round"
    round=$((round + 1))
done
