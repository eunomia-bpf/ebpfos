#!/bin/busybox sh
# Exercise ordinary terminal input flushing alongside BusyBox state changes.
set -e
saved=$(stty -F /dev/ttyS0 -g)
trap 'stty -F /dev/ttyS0 "$saved"' EXIT
trap 'exit 143' HUP INT TERM
i=0
while [ "$i" -lt 4 ]; do
 stty -F /dev/ttyS0 9600
 /terminal-input /dev/ttyS0
 stty -F /dev/ttyS0 "$saved"
 test "$(stty -F /dev/ttyS0 -g)" = "$saved"
 printf 'tty-flush-cycle %s 9600 restored\n' "$i"
 i=$((i+1))
done
/scheduler-load
