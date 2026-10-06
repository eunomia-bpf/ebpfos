#!/bin/busybox sh
set -eu
/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello'
/bin/v-list-workload
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing
n=0
while [ "$n" -lt 32 ]; do
    test -d /sys/kernel/tracing/events
    /bin/busybox ls /sys/kernel/tracing/events >/dev/null
    n=$((n + 1))
done
/bin/busybox umount /sys/kernel/tracing
echo 'tracefs event lookups: 32 rounds'
