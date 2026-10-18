#!/bin/busybox sh
# Ordinary BusyBox pipe/allocator traffic persists across named switch points.
set -eu
iteration=0
echo iteration,completed_commands,correct > /output/background-checks.csv
while :; do
 result="$(/bin/busybox printf 'runtime-pipe-0123456789\n' | /bin/busybox sha256sum)"
 [ "$result" = "c8a7e2316bddb2944cf916981d16440e3f5882289f343e545933f81117868b0a  -" ] || exit 1
 phase=0
 if [ -f /output/command-replies.jsonl ]; then
  phase="$(/bin/busybox wc -l < /output/command-replies.jsonl)"
 fi
 echo "$iteration,$phase,1" >> /output/background-checks.csv
 iteration=$((iteration + 1))
 [ ! -f /tmp/rt-background-stop ] || break
done
