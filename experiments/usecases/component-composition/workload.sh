#!/bin/busybox sh
# The unmodified application of the composition runs: BusyBox file activity
# on the ext4 disk and one loopback TCP stream between two BusyBox nc.
# usage: workload.sh DIR SECONDS [STOP-FILE]
# With STOP-FILE it runs until that file exists and writes its progress to
# DIR/../progress; otherwise it runs SECONDS seconds.
bb=/bin/busybox
dir=$1 seconds=$2 stop=${3:-}
$bb nc -l -p 5000 > /dev/null &
server=$!
$bb sleep 1
(
 i=0
 while [ -z "$stop" ] || [ ! -f "$stop" ]; do
  [ -n "$stop" ] || [ $i -lt $((seconds * 10)) ] || break
  echo "line $i"
  $bb usleep 100000
  i=$((i + 1))
 done
) | $bb nc 127.0.0.1 5000 &
client=$!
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
