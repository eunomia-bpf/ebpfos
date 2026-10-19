#!/bin/busybox sh
# Deterministic ordinary procfs reads for any shared named-function run.
set -eu
scratch=/tmp/rt-proc-readback
mkdir -p "$scratch"
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
round=0
while [ "$round" -lt 8 ]; do
    for path in /proc/filesystems /proc/misc /proc/bus/input/devices /proc/bus/input/handlers; do
        key=${path##*/}
        cat "$path" > "$scratch/current"
        if [ "$round" -eq 0 ]; then
            cp "$scratch/current" "$scratch/$key"
        fi
        cmp "$scratch/current" "$scratch/$key"
        digest=$(sha256sum "$scratch/current")
        digest=${digest%% *}
        printf '%s,%s,%s,1\n' "$round" "$path" "$digest"
    done
    round=$((round + 1))
done
