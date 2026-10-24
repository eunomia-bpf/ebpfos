#!/bin/busybox sh
case "$RT_NATIVE_GENERATION" in
 2) expected=7 ;;
 *) expected=0 ;;
esac
exec /native-workload "$expected"
