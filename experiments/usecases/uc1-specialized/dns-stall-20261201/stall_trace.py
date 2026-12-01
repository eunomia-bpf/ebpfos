"""Guest-side tracefs window for the DNS fast-path stall diagnosis (diagnostic jobs only)."""
import json,time
from pathlib import Path
ROOT=Path('/sys/kernel/tracing')
KPROBES=['tcp_sendmsg sk=$arg1:x64 size=$arg3:x64','tcp_recvmsg sk=$arg1:x64','sock_def_readable sk=$arg1:x64','tcp_write_xmit sk=$arg1:x64 mss=$arg2:x64 nonagle=$arg3:x64',
 'ip_queue_xmit sk=$arg1:x64','tcp_rcv_established sk=$arg1:x64 skb=$arg2:x64','tcp_add_backlog sk=$arg1:x64 skb=$arg2:x64','release_sock sk=$arg1:x64','tcp_release_cb sk=$arg1:x64',
 'tcp_send_delayed_ack sk=$arg1:x64','tcp_send_ack sk=$arg1:x64','tcp_delack_timer_handler sk=$arg1:x64','tcp_write_timer_handler sk=$arg1:x64',
 'inet_csk_accept sk=$arg1:x64','tcp_v4_connect sk=$arg1:x64','ep_poll ep=$arg1:x64','do_sys_poll','do_select','__sys_sendto fd=$arg1:x64','__sys_recvfrom fd=$arg1:x64']
EVENTS=['tcp/tcp_probe','tcp/tcp_retransmit_skb','tcp/tcp_send_reset','tcp/tcp_receive_reset','tcp/tcp_destroy_sock','sock/inet_sock_set_state','sched/sched_wakeup','sched/sched_switch']
FILTERS={'sched/sched_wakeup':'comm == "dnsperf"','sched/sched_switch':'prev_comm == "dnsperf" || next_comm == "dnsperf"'}
def write(name,value):
 (ROOT/name).write_text(value)
def setup():
 if not (ROOT/'tracing_on').exists():
  import subprocess
  subprocess.run(['/bin/busybox','mkdir','-p',str(ROOT)],check=True);subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(ROOT)],check=True)
 write('tracing_on','0');write('current_tracer','nop');write('events/enable','0');write('kprobe_events','')
 write('buffer_size_kb','49152');write('trace','')
 status=dict(kprobes={},events={})
 for spec in KPROBES:
  name='k_'+spec.split()[0].strip('_')
  try:
   with (ROOT/'kprobe_events').open('a') as f:f.write('p:ks/%s %s\n'%(name,spec))
   write('events/ks/%s/enable'%name,'1');status['kprobes'][name]='ok'
  except OSError as error:status['kprobes'][name]=repr(error)
 for event in EVENTS:
  try:
   if event in FILTERS:write('events/%s/filter'%event,FILTERS[event])
   write('events/%s/enable'%event,'1');status['events'][event]='ok'
  except OSError as error:status['events'][event]=repr(error)
 return status
def window(delay,length,out):
 """Trace `length` seconds starting `delay` seconds from now; write the trace and the probe status under `out`."""
 status=setup();time.sleep(delay);write('tracing_on','1');time.sleep(length);write('tracing_on','0')
 text=(ROOT/'trace').read_text();(out/'stall.trace').write_text(text)
 status['tracing_on_after']=(ROOT/'tracing_on').read_text().strip()
 status['error_log']=(ROOT/'error_log').read_text()[-3000:] if (ROOT/'error_log').exists() else None
 status['enabled']={e:(ROOT/('events/%s/enable'%e)).read_text().strip() for e in EVENTS if (ROOT/('events/%s/enable'%e)).exists()}
 status['lines']=text.count('\n');(out/'stall-trace.json').write_text(json.dumps(status,indent=1)+'\n')
