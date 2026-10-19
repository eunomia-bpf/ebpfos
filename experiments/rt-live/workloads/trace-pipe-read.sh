#!/bin/busybox sh
# Blocking tracefs reads through the kernel's normal wait/wakeup paths.
set -eu
root=/sys/kernel/tracing
mkdir -p "$root"
if [ ! -d "$root/events" ]; then mount -t tracefs tracefs "$root"; fi
instance=$root/instances/rt-pipe-read
mkdir "$instance"
child=
cleanup() {
    if [ -n "$child" ]; then kill "$child" 2>/dev/null || true; wait "$child" 2>/dev/null || true; fi
    printf '0\n' > "$instance/tracing_on"
    rm -f /tmp/rt-pipe-read.out
    rmdir "$instance"
}
trap cleanup EXIT HUP INT TERM
printf 'nop\n' > "$instance/current_tracer"
printf '1\n' > "$instance/tracing_on"
round=0
while [ "$round" -lt 16 ]; do
    /bin/busybox dd if="$instance/trace_pipe" of=/tmp/rt-pipe-read.out bs=4096 count=1 2>/dev/null &
    child=$!
    # Give the ordinary reader an empty-buffer wait before publishing data.
    /bin/busybox sleep 0.02
    printf 'rt-pipe-read-%s\n' "$round" > "$instance/trace_marker"
    wait "$child"
    child=
    /bin/busybox grep -q "rt-pipe-read-$round" /tmp/rt-pipe-read.out
    printf 'trace-read,%s,1,1\n' "$round"
    round=$((round + 1))
done
