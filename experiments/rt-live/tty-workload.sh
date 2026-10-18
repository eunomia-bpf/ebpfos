#!/bin/busybox sh
# Exercise ordinary BusyBox callers of the linked TTY component.
set -e
saved=$(stty -F /dev/ttyS0 -g)
trap 'stty -F /dev/ttyS0 "$saved"' EXIT
trap 'exit 143' HUP INT TERM
i=0
while [ "$i" -lt 4 ]; do
 stty -F /dev/ttyS0 9600
 test "$(stty -F /dev/ttyS0 speed)" = 9600
 stty -F /dev/ttyS0 "$saved"
 test "$(stty -F /dev/ttyS0 -g)" = "$saved"
 printf 'RT_TTY_PROBE\n' > /dev/console
 printf 'tty-cycle %s 9600 restored\n' "$i"
 i=$((i+1))
done
/scheduler-load
