#!/bin/sh
exec /bin/busybox taskset -c 1 /native-workload --stress
