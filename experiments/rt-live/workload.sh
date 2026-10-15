#!/bin/busybox sh
# One deterministic OS workload for every selected function, with real callers.
set -e
if [ "${RT_CPU_HOTPLUG:-0}" = 1 ]; then
 online=/sys/devices/system/cpu/cpu3/online
 test -w "$online"
 printf '0\n' > "$online"
 test "$(cat "$online")" = 0
 printf '1\n' > "$online"
 test "$(cat "$online")" = 1
 printf 'cpu-online 3 0 1\n'
fi
if [ -x /scheduler-load ]; then /scheduler-load; fi
cat /proc/self/stat > /dev/null
mkdir -p /tmp/live-work
i=0
while [ "$i" -lt 16 ]; do
 printf 'live-update %s\n' "$i" > /tmp/live-work/input
 cp /tmp/live-work/input /tmp/live-work/copy
 cmp /tmp/live-work/input /tmp/live-work/copy
 cat /tmp/live-work/copy
 mkdir /tmp/live-work/directory
 ln -s input /tmp/live-work/link
 test -f /tmp/live-work/link
 readlink /tmp/live-work/link
 rm /tmp/live-work/link /tmp/live-work/copy
 rmdir /tmp/live-work/directory
 sh -c 'trap "exit 0" USR1; kill -USR1 $$; exit 7'
 j=0
 while [ "$j" -lt 4 ]; do
  sh -c 'i=0; s=0; while [ "$i" -lt 2048 ]; do s=$((s+i)); i=$((i+1)); done; test "$s" -eq 2096128' &
  j=$((j+1))
 done
 wait
 i=$((i+1))
done
rm /tmp/live-work/input
rmdir /tmp/live-work
