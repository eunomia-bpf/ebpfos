#!/bin/busybox sh
set -eu
b=/bin/busybox
$b mkdir -p /tmp/work /dev/shm
for i in $($b seq 1 24); do
  $b mkdir -p /tmp/work/dir$i
  $b printf 'alpha-%s beta-%s\ngamma delta\n' "$i" "$i" > /tmp/work/dir$i/input
  $b cp /tmp/work/dir$i/input /tmp/work/dir$i/copy
  $b cmp /tmp/work/dir$i/input /tmp/work/dir$i/copy
  $b grep gamma /tmp/work/dir$i/input >/dev/null
  $b stat /tmp/work/dir$i/input >/dev/null
  $b ls /sys/class /proc/sys/kernel >/dev/null
  $b readlink /proc/self/exe >/dev/null
  $b cat /proc/self/status /proc/meminfo >/dev/null
  $b echo kernel-loop-prototype > /proc/sys/kernel/hostname
  if [ -f /sys/kernel/mm/transparent_hugepage/enabled ]; then $b echo madvise > /sys/kernel/mm/transparent_hugepage/enabled; fi
  $b cat /tmp/work/dir$i/input | $b wc -c
 done
$b find /tmp/work -name input | $b sort | $b wc -l
$b cat /tmp/work/dir1/input | $b sha256sum
$b rm -r /tmp/work
$b echo WORKLOAD_COMPLETE
