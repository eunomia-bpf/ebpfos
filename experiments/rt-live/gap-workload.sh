#!/bin/busybox sh
# Ordinary applications exercise admitted survivors through existing sysfs callers.
set -e
/bin/busybox sh /workload.sh
count=0
for attribute in /sys/bus/*/drivers_autoprobe; do
 test -f "$attribute" || continue
 original=$(cat "$attribute")
 case "$original" in
  0) other=1 ;;
  1) other=0 ;;
  *) exit 21 ;;
 esac
 printf '%s\n' "$other" > "$attribute"
 test "$(cat "$attribute")" = "$other"
 printf '%s\n' "$original" > "$attribute"
 test "$(cat "$attribute")" = "$original"
 count=$((count+1))
done
test "$count" -gt 0
printf 'bus-autoprobe %s toggled-and-restored\n' "$count"
