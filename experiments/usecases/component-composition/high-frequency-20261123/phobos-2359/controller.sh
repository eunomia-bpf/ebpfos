set +e
trace_root=/sys/kernel/tracing
/bin/busybox mkdir -p "$trace_root"
[ -e "$trace_root/tracing_on" ] || /bin/busybox mount -t tracefs tracefs "$trace_root"
/bin/busybox gzip -1 < "$trace_root/trace" > /output/previous.trace.gz
for source in "$trace_root"/per_cpu/cpu*/stats; do
 target=/output/trace-stats/before/${source#"$trace_root/"}
 /bin/busybox mkdir -p "${target%/*}"
 /bin/busybox cat "$source" > "$target"
done
trace_root=/sys/kernel/tracing
/bin/busybox mkdir -p "$trace_root"
if [ ! -e "$trace_root/tracing_on" ]; then
 /bin/busybox mount -t tracefs tracefs "$trace_root"
fi
echo 0 > "$trace_root/tracing_on"
echo nop > "$trace_root/current_tracer"
echo mono > "$trace_root/trace_clock"
echo 32768 > "$trace_root/buffer_size_kb"
echo 0 > "$trace_root/events/enable"
echo 1 > "$trace_root/events/"sched/sched_process_fork/enable
echo 1 > "$trace_root/events/"sched/sched_process_exit/enable
echo 1 > "$trace_root/events/"workqueue/workqueue_queue_work/enable
echo 1 > "$trace_root/events/"workqueue/workqueue_execute_start/enable
echo 1 > "$trace_root/events/"workqueue/workqueue_execute_end/enable
echo 1 > "$trace_root/events/"timer/hrtimer_start/enable
echo 1 > "$trace_root/events/"timer/hrtimer_expire_entry/enable
echo 1 > "$trace_root/events/"timer/hrtimer_expire_exit/enable
echo 1 > "$trace_root/events/"timer/hrtimer_cancel/enable
{
echo sched/sched_process_fork
/bin/busybox cat "$trace_root/events/"sched/sched_process_fork/filter
/bin/busybox cat "$trace_root/events/"sched/sched_process_fork/trigger
echo sched/sched_process_exit
/bin/busybox cat "$trace_root/events/"sched/sched_process_exit/filter
/bin/busybox cat "$trace_root/events/"sched/sched_process_exit/trigger
echo workqueue/workqueue_queue_work
/bin/busybox cat "$trace_root/events/"workqueue/workqueue_queue_work/filter
/bin/busybox cat "$trace_root/events/"workqueue/workqueue_queue_work/trigger
echo workqueue/workqueue_execute_start
/bin/busybox cat "$trace_root/events/"workqueue/workqueue_execute_start/filter
/bin/busybox cat "$trace_root/events/"workqueue/workqueue_execute_start/trigger
echo workqueue/workqueue_execute_end
/bin/busybox cat "$trace_root/events/"workqueue/workqueue_execute_end/filter
/bin/busybox cat "$trace_root/events/"workqueue/workqueue_execute_end/trigger
echo timer/hrtimer_start
/bin/busybox cat "$trace_root/events/"timer/hrtimer_start/filter
/bin/busybox cat "$trace_root/events/"timer/hrtimer_start/trigger
echo timer/hrtimer_expire_entry
/bin/busybox cat "$trace_root/events/"timer/hrtimer_expire_entry/filter
/bin/busybox cat "$trace_root/events/"timer/hrtimer_expire_entry/trigger
echo timer/hrtimer_expire_exit
/bin/busybox cat "$trace_root/events/"timer/hrtimer_expire_exit/filter
/bin/busybox cat "$trace_root/events/"timer/hrtimer_expire_exit/trigger
echo timer/hrtimer_cancel
/bin/busybox cat "$trace_root/events/"timer/hrtimer_cancel/filter
/bin/busybox cat "$trace_root/events/"timer/hrtimer_cancel/trigger
} > /output/witness.trace-setup
echo 1 > "$trace_root/tracing_on"
trace_prefix=witness
trace_reader_pids=
trace_separator=
echo "[" > "/output/$trace_prefix.trace-parts.json"
for trace_cpu in "$trace_root"/per_cpu/cpu*; do
 trace_cpu_name=${trace_cpu##*/}
 trace_name="$trace_prefix.$trace_cpu_name.trace.gz"
 /usr/local/bin/trace-drain "$trace_cpu/trace_pipe" "$trace_root/tracing_on" "/output/$trace_prefix.$trace_cpu_name.reader.rc" | /bin/busybox gzip -1 > "/output/$trace_name" &
 trace_reader_pids="$trace_reader_pids $!"
 printf '%s"%s"' "$trace_separator" "$trace_name" >> "/output/$trace_prefix.trace-parts.json"
 trace_separator=,
done
echo "]" >> "/output/$trace_prefix.trace-parts.json"

for side in selected peer; do
 group=nginx
 [ "$side" != peer ] || group=peer
 for tid in $(/bin/busybox cat /sys/fs/cgroup/case4-$group/cgroup.threads); do
  echo "M10V1 event=scope pid=$tid scope=$side" > "$trace_root/trace_marker"
 done
 (
 /bin/busybox sh -c 'echo 0 > "$1/cgroup.procs"; echo $$ > /output/$2-producer.pid; echo "M10V1 event=scope pid=$$ scope=$2" > /sys/kernel/tracing/trace_marker; exec /usr/bin/python3.12 -u /m10-probe.py --scope "$2" --seconds 3600 --interval-ms 1 --timer-ms 100' sh /sys/fs/cgroup/case4-$group "$side" | /bin/busybox gzip -1 > /output/$side-probe.jsonl.gz
 /bin/busybox touch /output/$side-probe.done
 ) &
done
echo "$trace_reader_pids" > /output/trace-reader-pids
set +e
bb=/bin/busybox
trace_root=/sys/kernel/tracing
$bb mkdir -p /run /sys/fs/cgroup/stage-A /sys/fs/cgroup/stage-B
$bb mkfifo /run/release-A /run/release-B
/image-link --result /output/A.tx.json --jit-metadata --cgroup /sys/fs/cgroup/stage-A /A/image.tsv -- $bb sh /hold.sh /output/A.ready /run/release-A > /output/A.load.log 2> /output/A.load.stderr &
first=$!
/image-link --result /output/B.tx.json --jit-metadata --cgroup /sys/fs/cgroup/stage-B /B/image.tsv -- $bb sh /hold.sh /output/B.ready /run/release-B > /output/B.load.log 2> /output/B.load.stderr &
second=$!
while [ ! -e /output/A.ready ] || [ ! -e /output/B.ready ]; do
 kill -0 "$first" 2>/dev/null && kill -0 "$second" 2>/dev/null || break
 $bb sleep 0.05
done
/usr/bin/python3.12 /m10-controller.py --library /libcomponent.so --a-plan /A/image.tsv --a-log /output/A.load.log --b-plan /B/image.tsv --b-log /output/B.load.log --cgroup /sys/fs/cgroup/case4-nginx --cycles 2000 --hold-ms 20 --fixed-seconds 80 > /output/policy.json 2> /output/policy.stderr
status=$?
echo "$status" > /output/policy.rc
$bb sleep 2
trace_reader_pids=$($bb cat /output/trace-reader-pids)
echo 0 > "$trace_root/tracing_on"
trace_reader_rc=0
for trace_reader_pid in $trace_reader_pids; do
 wait "$trace_reader_pid" || trace_reader_rc=$?
done
for trace_cpu in "$trace_root"/per_cpu/cpu*; do
 trace_cpu_name=${trace_cpu##*/}
 if read -r trace_drain_rc < "/output/witness.$trace_cpu_name.reader.rc"; then
  [ "$trace_drain_rc" = 0 ] || trace_reader_rc=$trace_drain_rc
 else trace_reader_rc=1; fi
done
echo "$trace_reader_rc" > /output/witness.trace-reader.rc
for trace_stats in "$trace_root"/per_cpu/cpu*/stats; do
 echo "$trace_stats"
 /bin/busybox cat "$trace_stats"
done > /output/witness.trace-stats
for source in "$trace_root"/per_cpu/cpu*/stats; do
 target=/output/trace-stats/after/${source#"$trace_root/"}
 /bin/busybox mkdir -p "${target%/*}"
 /bin/busybox cat "$source" > "$target"
done

for side in selected peer; do
 kill "$($bb cat /output/$side-producer.pid)"
 while [ ! -e /output/$side-probe.done ]; do $bb sleep 0.05; done
done
kill -0 "$first" 2>/dev/null && echo release > /run/release-A
kill -0 "$second" 2>/dev/null && echo release > /run/release-B
wait "$first"; echo $? > /output/A.rc
wait "$second"; echo $? > /output/B.rc
exit "$status"
