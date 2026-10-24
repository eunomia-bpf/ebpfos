#!/bin/sh
if [ -e /native-imports.tsv ] && [ ! -e /output/native-imports.csv ]; then
 while read -r original alias; do
  first=$(/bin/busybox awk -v name="$original" '$3==name{print $1;exit}' /proc/kallsyms)
  second=$(/bin/busybox awk -v name="$alias" '$3==name{print $1;exit}' /proc/kallsyms)
  # LLVM can retain only the public name when materializing a C alias.
  [ -n "$first" ] || first="$second"
  [ -n "$first" ] && [ "$first" = "$second" ] || exit 3
  echo "$original,$alias,$first,$second" >> /output/native-imports.csv
 done < /native-imports.tsv
fi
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
