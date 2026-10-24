#!/bin/sh
if [ ! -e /proc/rt_native_unit ]; then
 arguments=""
 if [ -e /probe-symbols ]; then
  while read -r parameter symbol; do
   address=$(/bin/busybox awk -v name="$symbol" '$3==name{print $1;exit}' /proc/kallsyms)
   [ -n "$address" ] || exit 2
   arguments="$arguments $parameter=0x$address"
  done < /probe-symbols
 fi
 /bin/busybox insmod /rt_unit_probe.ko $arguments || exit 1
fi
if [ -e /rt_stack_audit.ko ]; then
 if [ ! -e /proc/rt_stack_audit ]; then
  /bin/busybox insmod /rt_stack_audit.ko || exit 1
 fi
 /bin/busybox cat /proc/rt_stack_audit > /output/stack-audit.csv || exit 1
fi
exec /unit-workload
