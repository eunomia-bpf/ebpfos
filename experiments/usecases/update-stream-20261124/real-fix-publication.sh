#!/bin/sh
# Experiment controller: existing loader and approved program-reference holder.
# Services have warmed up and clients are active before this hook runs.
set +e
bb=/bin/busybox
/usr/local/bin/bpftool -j prog show > /output/real-fix-programs-before.json
$bb cat /proc/meminfo > /output/real-fix-memory-before
/usr/local/bin/image-link --result /output/publication.json --jit-metadata \
 --load-verified-tiers --cgroup /sys/fs/cgroup/case4-database \
 /switch/image.tsv -- /usr/bin/python3.12 /segment-control.py \
 --library /libcomponent.so --bpftool /usr/local/bin/bpftool \
 --retained-version "real-fix/$1" \
 --retention-result /output/retained-real-fix.json \
 --retained-command /bin/busybox sh /case4-hold.sh \
 > /output/publication.stdout 2> /output/publication.stderr
status=$?
/usr/local/bin/bpftool -j prog show > /output/real-fix-programs-after-withdraw.json
$bb cat /proc/meminfo > /output/real-fix-memory-after-withdraw
if [ -r /output/retained-real-fix.json ]; then
 holder=$($bb awk '/"holder_pid":/ { gsub(/,/, "", $2); print $2; exit }' /output/retained-real-fix.json)
 if [ -n "$holder" ]; then
  $bb cat /proc/"$holder"/stat > /output/real-fix-holder-after-withdraw.stat
  for file in /proc/"$holder"/fdinfo/*; do
   echo "$file"
   $bb cat "$file"
  done > /output/real-fix-holder-after-withdraw.fdinfo
 fi
fi
# The independent holder lives until guest shutdown; this script never kills it.
exit "$status"
