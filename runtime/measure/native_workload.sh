#!/bin/sh
set -eu
bb=/bin/busybox
if [ -x /syscall-observer ] && [ "$#" -eq 0 ]; then
 exec /syscall-observer /bin/busybox sh /workload traced
fi
$bb mkdir -p /dev/pts
if ! $bb awk '$5=="/dev/pts" && / - devpts / {found=1} END {exit !found}' /proc/self/mountinfo; then
 $bb mount -t devpts devpts /dev/pts
fi
generation=${RT_NATIVE_GENERATION:-0}
$bb awk '$5=="/dev/pts" {print}' /proc/self/mountinfo >> "/output/devpts-mounts-$generation.txt"
traced=0
$bb mkdir -p /sys/kernel/tracing
$bb mount -t tracefs tracefs /sys/kernel/tracing 2>/dev/null || true
trace=/sys/kernel/tracing
if [ -f "$trace/available_filter_functions" ] && $bb grep -q '__ebpfos_native_version' "$trace/available_filter_functions"; then
 echo 0 > "$trace/tracing_on"
 echo "${RT_NATIVE_TRACE_BUFFER_KB:-8192}" > "$trace/buffer_size_kb"
 echo function > "$trace/current_tracer"
 echo '__ebpfos_native_version*' > "$trace/set_ftrace_filter"
 echo > "$trace/set_ftrace_pid"
 echo 0 > "$trace/options/function-fork"
 if [ "${RT_NATIVE_TRACE_SCOPE:-all}" = foreground ]; then
  echo 1 > "$trace/options/function-fork"
  echo "$$" > "$trace/set_ftrace_pid"
 fi
 {
  echo "scope=${RT_NATIVE_TRACE_SCOPE:-all} root_pid=$$"
  echo "buffer_size_kb=$($bb cat "$trace/buffer_size_kb")"
  echo "buffer_total_size_kb=$($bb cat "$trace/buffer_total_size_kb")"
  $bb cat "$trace/set_ftrace_pid" "$trace/options/function-fork"
 } >> "/output/trace-settings-$generation.txt"
 echo > "$trace/trace"
 echo 1 > "$trace/tracing_on"
 traced=1
fi
$bb mkdir -p /tmp/rt-image-work
$bb dd if=/dev/zero of=/tmp/rt-image-work/input bs=4096 count=16 2>/dev/null
$bb cp /tmp/rt-image-work/input /tmp/rt-image-work/copy
$bb cmp /tmp/rt-image-work/input /tmp/rt-image-work/copy
$bb sha256sum /tmp/rt-image-work/copy
pids=""
for i in 1 2 3 4 5 6 7 8; do
 (
  n=1
  while [ "$n" -le 32 ]; do echo "$((n*n))"; n=$((n+1)); done |
   $bb sort -n | $bb awk '{s+=$1} END {print s}' > /tmp/rt-image-work/worker-$i
 ) &
 pids="$pids $!"
done
for pid in $pids; do wait "$pid"; done
$bb cat /tmp/rt-image-work/worker-* | $bb sort | $bb uniq -c
$bb tar -cf /tmp/rt-image-work/archive -C /tmp/rt-image-work copy
$bb mkdir -p /tmp/rt-image-work/unpack
$bb tar -xf /tmp/rt-image-work/archive -C /tmp/rt-image-work/unpack
$bb cmp /tmp/rt-image-work/input /tmp/rt-image-work/unpack/copy
$bb mv /tmp/rt-image-work/copy /tmp/rt-image-work/moved
$bb rm -rf /tmp/rt-image-work
/native-subsystems
if [ "$traced" -eq 1 ]; then
 echo 0 > "$trace/tracing_on"
 $bb cat "$trace/trace" >> "/output/executed-generation-$generation.trace"
 echo 0 > "$trace/options/function-fork"
 echo > "$trace/set_ftrace_pid"
 echo nop > "$trace/current_tracer"
fi
echo workload-ok
