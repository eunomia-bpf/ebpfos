#!/bin/sh
# Regular Linux signals; no runtime-specific call or test entry.
set -eu
printf 'iteration,completed_commands,correct\n' > /output/background-checks.csv
iteration=0
while [ ! -e /tmp/rt-background-stop ]; do
    result=$(/signal-round)
    correct=0
    [ "$result" = 'signals:64:ok' ] && correct=1
    phase=0
    if [ -f /output/command-replies.jsonl ]; then
        phase=$(/bin/busybox wc -l < /output/command-replies.jsonl)
    fi
    printf '%s,%s,%s\n' "$iteration" "$phase" "$correct" >> /output/background-checks.csv
    [ "$correct" -eq 1 ]
    iteration=$((iteration + 1))
done
