#!/bin/sh
set -eu
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1
b=/bin/busybox
$b mount -t bpf bpf /sys/fs/bpf
echo 1 > /proc/sys/net/core/bpf_jit_kallsyms
$b ip link set lo up
$b mkdir -p /sys/fs/cgroup
$b mount -t cgroup2 none /sys/fs/cgroup
$b mkdir /sys/fs/cgroup/inside /sys/fs/cgroup/outside
$b mkdir -p /trace
$b mount -t tracefs tracefs /trace
echo 1 > /trace/events/tcp/tcp_cong_state_set/enable
echo 1 > /trace/events/tcp/tcp_retransmit_skb/enable
write_timer=$($b awk '$3=="tcp_write_timer" {print $1}' /proc/kallsyms)
test -n "$write_timer"
for event in timer_start timer_expire_entry; do
 echo "function == 0x$write_timer" > /trace/events/timer/$event/filter
 echo 1 > /trace/events/timer/$event/enable
done
echo 1 > /trace/events/timer/timer_expire_exit/enable
echo "stacktrace if function == 0x$write_timer" > /trace/events/timer/timer_start/trigger
echo stacktrace > /trace/events/tcp/tcp_retransmit_skb/trigger
echo 1 > /trace/tracing_on
ebpfos() { /usr/bin/python3.12 -c "from runtime.cli import main; raise SystemExit(main())" "$@"; }
/work > /output/worker.log 2>/output/worker.err &
target=$!
echo "$target" >/output/target
while ! test -p /done; do kill -0 "$target"; $b sleep 0.02; done
scope=cgroup
if test -f /direct; then
 read -r scope < /direct
 echo "$scope" > /output/direct
 echo mono > /trace/trace_clock
 echo 'p:timeout/native_body retransmits_timed_out+7' > /trace/kprobe_events
 echo stacktrace > /trace/events/timeout/native_body/trigger
 echo 1 > /trace/events/timeout/native_body/enable
 $b cat /trace/kprobe_events > /output/native_probe
fi
for phase in before live partial after; do
 set -- --scope "$scope"
 if [ "$scope" = cgroup ]; then set -- "$@" --cgroup /sys/fs/cgroup/inside; fi
 case "$phase" in
  live) $b sleep 1; ebpfos publish /rate --policy safe --library /libcomponent.so "$@" >/output/rate.json 2>/output/rate.err
  /info retransmits_tim >/output/timer.bin 2>/output/timer.info
  /info tcp_rate_skb_se >/output/writer.bin 2>/output/writer.info
  ebpfos publish /readers --policy safe --library /libcomponent.so "$@" >/output/publish.json 2>/output/publish.err ;;
  partial) ebpfos rollback >/output/rollback.json
  /info retransmits_tim > /output/partial.bin 2> /output/partial.info
  $b cmp /output/timer.bin /output/partial.bin ;;
  after) ebpfos rollback >/output/rate-rollback.json ;;
 esac
 if [ "$phase" = live ]; then
  /info cubictcp_init > /output/init.bin 2>/output/init.info
  /info > "/output/$phase.bin" 2>"/output/$phase.info"
 fi
 ebpfos list > "/output/$phase.list"
 $b grep -E '(cubictcp_init|cubictcp_state|tcp_init_congestion_control|tcp_set_ca_state|tcp_enter_loss|retransmits_tim|tcp_rate_skb_sent)' /proc/kallsyms > "/output/$phase.syms"
 if test -f /direct; then
  case "$phase" in
   live|partial) cases="ciiisb cooosb cooisb ciiosb ciiiss" ;;
   *) cases="aiiisb" ;;
  esac
 else
  case "$phase" in
   live) cases="aiiipp1 biiipp1 aooopp aooipp aiiopp aiiipp2 biiipp2 aiiiss aiiipp3 biiipp3 ciiipp1 cooopp cooipp ciiopp ciiiss ciiipp2 ciiipp3" ;;
   partial) cases="ciiipp1 cooopp cooipp ciiopp ciiipp2" ;;
   *) cases="aiiipp" ;;
  esac
 fi
 for task in $cases; do
  rn=$($b awk '$3=="retransmits_timed_out" {print $1}' "/output/$phase.syms")
  cn=$($b awk '$3=="tcp_rate_skb_sent" {print $1}' "/output/$phase.syms")
  test -n "$rn" && test -n "$cn"
  rn=$($b printf '%x' "$((0x$rn + 7))")
  cn=$($b printf '%x' "$((0x$cn + 57))")
  set -- -e "mem:0x$rn:x" -e "mem:0x$cn:x"
  rj= cj=
  if [ "$phase" = live ] || [ "$phase" = partial ]; then
   timer=$($b awk '$2=="retransmits_tim" {print $3}' /output/timer.info)
   scalar=$($b awk '$2=="retransmits_tim" {print $8}' /output/timer.info)
   test -n "$timer" && test -n "$scalar"
   rj=$($b printf '%x' "$((0x$scalar + 29))")
   case "$task" in
    c*) # Keep the native body probe alongside call, local body and return.
     cn=$($b printf '%x' "$((0x$timer + 146))")
     cj=$($b printf '%x' "$((0x$timer + 151))") ;;
    *)
     cj=$($b awk '$2=="tcp_rate_skb_se" {print $3}' /output/writer.info)
     cn=$($b awk '$2=="cubictcp_init" {print $3}' /output/live.info)
     rn=$($b awk '$2=="cubictcp_state" {print $3}' /output/live.info)
     test -n "$cj" && test -n "$cn" && test -n "$rn"
     cj=$($b printf '%x' "$((0x$cj + 343))")
     cn=$($b printf '%x' "$((0x$cn + 12))")
     rn=$($b printf '%x' "$((0x$rn + 119))")
     case "$task" in
      b*) cn=$($b printf '%x' "$((0x$timer + 35))") ;;
     esac ;;
   esac
   set -- -e "mem:0x$rn:x" -e "mem:0x$cn:x" -e "mem:0x$rj:x"  -e "mem:0x$cj:x"
  fi
  echo "$rn $cn $rj $cj" > "/output/$phase-$task.sites"
  if test -f /direct; then set -- -k mono "$@"; fi
  set -- "$@" -- $b timeout 16 $b sh /exercise "$task"
  f=/output/$phase-$task
  echo > /trace/trace
  /perf record -q -a -c 1 -g -o "$f.data" "$@" > "$f.out" 2> "$f.err"
  $b cat /trace/trace > "$f.trace"
  /perf script -i "$f.data" > "$f.samples" 2> "$f.decode"
 done
done
echo quit >/go
wait "$target"
