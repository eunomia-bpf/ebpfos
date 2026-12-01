"""Guest-side tracefs window for the DNS fast-path stall diagnosis (diagnostic jobs only)."""
import json,time
from pathlib import Path
ROOT=Path('/sys/kernel/tracing')
# DNSperf names its threads perf-send-N and perf-recv-N. Kprobe events are rejected by this guest (EINVAL), so the window uses tracepoints only.
EVENTS=['tcp/tcp_probe','tcp/tcp_retransmit_skb','tcp/tcp_send_reset','tcp/tcp_receive_reset','tcp/tcp_destroy_sock','tcp/tcp_cong_state_set','sock/inet_sock_set_state',
 'sock/sock_rcvqueue_full','sock/sock_exceed_buf_limit','net/net_dev_xmit','skb/kfree_skb','timer/timer_expire_entry','sched/sched_wakeup','sched/sched_switch','raw_syscalls/sys_enter','raw_syscalls/sys_exit']
FILTERS={'raw_syscalls/sys_enter':'COMM ~ "perf-*"','raw_syscalls/sys_exit':'COMM ~ "perf-*"','sched/sched_wakeup':'comm ~ "perf-*"','sched/sched_switch':'prev_comm ~ "perf-*" || next_comm ~ "perf-*"'}
def write(name,value):
 (ROOT/name).write_text(value)
def setup():
 if not (ROOT/'tracing_on').exists():
  import subprocess
  subprocess.run(['/bin/busybox','mkdir','-p',str(ROOT)],check=True);subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(ROOT)],check=True)
 write('tracing_on','0');write('current_tracer','nop');write('events/enable','0')
 write('buffer_size_kb','49152');write('trace','')
 status=dict(events={})
 for event in EVENTS:
  try:
   if event in FILTERS:write('events/%s/filter'%event,FILTERS[event])
   write('events/%s/enable'%event,'1');status['events'][event]='ok'
  except OSError as error:status['events'][event]=repr(error)
 return status
def window(delay,length,out):
 """Trace `length` seconds starting `delay` seconds after the event setup finished; write the trace and the event status under `out`."""
 t0=time.monotonic();status=setup();status['setup_seconds']=time.monotonic()-t0;time.sleep(delay);write('tracing_on','1');time.sleep(length);write('tracing_on','0')
 text=(ROOT/'trace').read_text();(out/'stall.trace').write_text(text)
 status['lines']=text.count('\n');(out/'stall-trace.json').write_text(json.dumps(status,indent=1)+'\n')
