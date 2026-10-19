#!/bin/sh
# Ordinary process/procfs traffic during the shared named switch sequence.
set -eu
snapshot=/tmp/rt-process-census
trap 'rm -f "$snapshot"' EXIT HUP INT TERM
printf 'iteration,completed_commands,correct\n' > /output/background-checks.csv
iteration=0
while [ ! -e /tmp/rt-background-stop ]; do
    /bin/busybox ps > "$snapshot"
    correct=0
    if /bin/busybox grep -q '^ *1[[:space:]]' "$snapshot"; then
        correct=1
    fi
    phase=0
    if [ -f /output/command-replies.jsonl ]; then
        phase=$(/bin/busybox wc -l < /output/command-replies.jsonl)
    fi
    printf '%s,%s,%s\n' "$iteration" "$phase" "$correct" >> /output/background-checks.csv
    [ "$correct" -eq 1 ]
    iteration=$((iteration + 1))
done
