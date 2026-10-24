#!/bin/sh
if [ ! -e /proc/rt_native_unit ]; then
 /bin/busybox insmod /rt_unit_probe.ko || exit 1
fi
if [ -e /rt_stack_audit.ko ]; then
 if [ ! -e /proc/rt_stack_audit ]; then
  /bin/busybox insmod /rt_stack_audit.ko || exit 1
 fi
 /bin/busybox cat /proc/rt_stack_audit > /output/stack-audit.csv || exit 1
fi
exec /unit-workload
