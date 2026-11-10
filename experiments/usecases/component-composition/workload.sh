#!/bin/busybox sh
# The unmodified application of the composition runs: BusyBox file activity
# on the ext4 disk and one loopback TCP stream between two BusyBox nc, fed
# 64 KiB every 10 ms.
# usage: workload.sh DIR SECONDS [STOP-FILE]
# With STOP-FILE it runs until that file exists, writes the shell, server
# and client PIDs to DIR/../pids and its file rounds and stream blocks to
# DIR/../progress and DIR/../stream; otherwise it runs SECONDS seconds.
bb=/bin/busybox
dir=$1 seconds=$2 stop=${3:-}
# The server's input stays open while the application runs: BusyBox nc
# closes its connection when its input ends.
(
 if [ -n "$stop" ]; then
  while [ ! -f "$stop" ]; do $bb sleep 1; done
 else
  $bb sleep "$seconds"
 fi
) | $bb nc -l -p 5000 > /dev/null &
server=$!
$bb sleep 1
(
 i=0
 while [ -z "$stop" ] || [ ! -f "$stop" ]; do
  [ -n "$stop" ] || [ $i -lt $((seconds * 100)) ] || break
  $bb dd if=/dev/zero bs=64k count=1 2>/dev/null
  i=$((i + 1))
  [ -z "$stop" ] || echo "$i" > "$dir/../stream"
  $bb usleep 10000
 done
) | $bb nc 127.0.0.1 5000 &
client=$!
[ -z "$stop" ] || echo "$$ $server $client" > "$dir/../pids"
end=$(( $($bb date +%s) + seconds ))
n=0
while :; do
 if [ -n "$stop" ]; then [ ! -f "$stop" ] || break; else [ "$($bb date +%s)" -lt $end ] || break; fi
 $bb mkdir -p "$dir/w/$n"
 $bb dd if=/dev/zero of="$dir/w/$n/f" bs=4k count=8 2>/dev/null
 $bb cat "$dir/w/$n/f" > /dev/null
 $bb mv "$dir/w/$n/f" "$dir/w/$n/g"
 $bb ln -s g "$dir/w/$n/s"
 $bb stat "$dir/w/$n/s" > /dev/null
 $bb ls -l "$dir/w/$n" > /dev/null
 $bb rm -r "$dir/w/$n"
 $bb sync
 n=$((n + 1))
 [ -z "$stop" ] || echo "$n" > "$dir/../progress"
done
kill $client $server 2>/dev/null
wait $client
wait $server
echo "rounds $n"
