"""Guest-side tracefs capture for the DNS fast-path stall diagnosis (diagnostic jobs only)."""
import json,time
from pathlib import Path
ROOT=Path('/sys/kernel/tracing')
# DNSperf names its threads perf-send-N and perf-recv-N. Kprobe events are rejected by this guest (EINVAL), so the capture uses tracepoints only.
EVENTS=['tcp/tcp_probe','tcp/tcp_retransmit_skb','tcp/tcp_send_reset','tcp/tcp_receive_reset','tcp/tcp_destroy_sock','tcp/tcp_cong_state_set','sock/inet_sock_set_state',
 'sock/sock_rcvqueue_full','sock/sock_exceed_buf_limit','net/net_dev_xmit','skb/kfree_skb','timer/timer_expire_entry','sched/sched_wakeup','sched/sched_switch','raw_syscalls/sys_enter','raw_syscalls/sys_exit']
FILTERS={'raw_syscalls/sys_enter':'COMM ~ "perf-*"','raw_syscalls/sys_exit':'COMM ~ "perf-*"','sched/sched_wakeup':'comm ~ "perf-*"','sched/sched_switch':'prev_comm ~ "perf-*" || next_comm ~ "perf-*"'}
# The capture runs from the client start and stops at the first occurrence of the named condition, so the ring buffer holds the events that led up to it.
# poll: a DNSperf receiver thread's poll() returns 0 (syscall 7). reset: a TCP reset is sent or received, or a segment is retransmitted.
TRIGGERS={'poll':[('raw_syscalls/sys_exit','traceoff if COMM ~ "perf-recv*" && id == 7 && ret == 0')],
 'reset':[(event,'traceoff')for event in ('tcp/tcp_send_reset','tcp/tcp_receive_reset','tcp/tcp_retransmit_skb')]}
def write(name,value):
 (ROOT/name).write_text(value)
def start(mode):
 """Enable the events and the stop trigger of `mode`, then start tracing; returns the status that finish() completes."""
 t0=time.monotonic()
 if not (ROOT/'tracing_on').exists():
  import subprocess
  subprocess.run(['/bin/busybox','mkdir','-p',str(ROOT)],check=True);subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(ROOT)],check=True)
 write('tracing_on','0');write('current_tracer','nop');write('events/enable','0')
 write('buffer_size_kb','16384');write('trace','')
 status=dict(mode=mode,events={},triggers={})
 for event in EVENTS:
  try:
   if event in FILTERS:write('events/%s/filter'%event,FILTERS[event])
   write('events/%s/enable'%event,'1');status['events'][event]='ok'
  except OSError as error:status['events'][event]=repr(error)
 for event,condition in TRIGGERS[mode]:
  try:write('events/%s/trigger'%event,condition);status['triggers'][event+' '+condition]='ok'
  except OSError as error:status['triggers'][event+' '+condition]=repr(error)
 status['setup_seconds']=time.monotonic()-t0;write('tracing_on','1')
 return status
def finish(out,status):
 """Stop tracing; write the trace and the status under `out`. tracing_on_at_end 0 means the trigger stopped the trace."""
 status['tracing_on_at_end']=(ROOT/'tracing_on').read_text().strip();write('tracing_on','0')
 text=(ROOT/'trace').read_text();(out/'stall.trace').write_text(text)
 status['lines']=text.count('\n');(out/'stall-trace.json').write_text(json.dumps(status,indent=1)+'\n')
