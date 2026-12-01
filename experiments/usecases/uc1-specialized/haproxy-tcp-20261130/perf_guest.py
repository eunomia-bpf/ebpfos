"""Diagnostic guest driver: per-task CPU, interrupts, kprobe hit counts and a tracefs window of one HAProxy arm under wrk -c128 (no neighbour)."""
import gzip,json,os,re,subprocess,sys,time
from pathlib import Path
import haproxy_guest as H
OUT=Path('/output');TR=Path('/sys/kernel/tracing')
PHASE_SECONDS=10
WINDOW=1.0
CONNECTIONS=128
PROBES=['sk_psock_backlog','skb_send_sock','sk_psock_skb_redirect','sk_psock_verdict_data_ready','sk_psock_verdict_recv',
 '__sk_msg_recvmsg','tcp_recvmsg_locked','tcp_sendmsg_locked','tcp_v4_rcv','tcp_data_queue','tcp_ack','ep_poll_callback','sock_def_readable',
 'ebpfos_operations_resolve','ebpfos_operations_reserve','task_rule_resolve','ebpfos_task_rule_resume','ebpfos_rule_decision_get',
 'ebpfos_rule_decision_put','tcp_write_xmit','__tcp_cleanup_rbuf','sk_stream_wait_memory']
EVENTS=['sched/sched_switch','sched/sched_wakeup','workqueue/workqueue_execute_start','workqueue/workqueue_execute_end','raw_syscalls/sys_enter','raw_syscalls/sys_exit',
 'lock/contention_begin','lock/contention_end','mmap_lock/mmap_lock_start_locking','mmap_lock/mmap_lock_acquire_returned',
 'irq/softirq_entry','irq/softirq_exit','irq/irq_handler_entry']
FILTERS={'raw_syscalls/sys_enter':'COMM == "haproxy"','raw_syscalls/sys_exit':'COMM == "haproxy"'}

def wr(path,value):
 (TR/path).write_text(value)
def stat_cpu():
 return [int(x) for x in Path('/proc/stat').read_text().split('\n')[0].split()[1:]]
def table(name):
 rows={}
 for line in Path(name).read_text().split('\n')[1:]:
  if ':' in line:
   key,rest=line.split(':',1);vals=[]
   for x in rest.split():
    if x.isdigit():vals.append(int(x))
    else:break
   rows[key.strip()]=vals
 return rows
def tasks():
 rows={}
 for pid in os.listdir('/proc'):
  if not pid.isdigit():continue
  try:
   for tid in os.listdir('/proc/%s/task'%pid):
    base='/proc/%s/task/%s/'%(pid,tid)
    stat=Path(base+'stat').read_text();comm=stat[stat.index('(')+1:stat.rindex(')')];f=stat[stat.rindex(')')+2:].split()
    st=dict(l.split(':\t') for l in Path(base+'status').read_text().strip().split('\n') if ':\t' in l)
    rows[tid]=dict(comm=re.sub(r'\d+','N',comm),utime=int(f[11]),stime=int(f[12]),vol=int(st.get('voluntary_ctxt_switches',0)),invol=int(st.get('nonvoluntary_ctxt_switches',0)))
  except (OSError,ValueError):pass
 return rows
def aggregate(before,after):
 agg={}
 for tid,row in after.items():
  prior=before.get(tid,dict(utime=0,stime=0,vol=0,invol=0));a=agg.setdefault(row['comm'],dict(threads=0,utime=0,stime=0,vol=0,invol=0))
  a['threads']+=1
  for k in('utime','stime','vol','invol'):a[k]+=row[k]-prior[k]
 return agg
def bpf_stats(prog):
 import ctypes,struct
 from redis_bpf import bpf
 info=ctypes.create_string_buffer(256);bpf(15,struct.pack('IIQ',prog,256,ctypes.addressof(info)))
 return dict(run_time_ns=struct.unpack_from('Q',info,192)[0],run_cnt=struct.unpack_from('Q',info,200)[0])
def wrk(seconds,name):
 with open(OUT/(name+'.txt'),'w')as o:
  return subprocess.Popen(['wrk','--latency','-t4','-c%d'%CONNECTIONS,'-d%ds'%seconds,'http://127.0.0.1:8080/'],stdout=o,stderr=subprocess.STDOUT)
def probes():
 status={}
 for name in dict.fromkeys(PROBES):
  try:
   with open(TR/'kprobe_events','a')as f:f.write('p:px_%s %s\n'%(name,name))
   wr('events/kprobes/px_%s/enable'%name,'1');status[name]='ok'
  except OSError as e:status[name]=repr(e)
 return status
def snapshot(candidate,prog):
 return dict(cpu=stat_cpu(),soft=table('/proc/softirqs'),irq=table('/proc/interrupts'),tasks=tasks(),
  proxy=H.counters() if candidate else None,prog=bpf_stats(prog) if candidate else None)
def main():
 candidate=sys.argv[1]=='candidate';prog=None;result=dict(candidate=candidate,connections=CONNECTIONS,phase_seconds=PHASE_SECONDS)
 if not (TR/'tracing_on').exists():
  subprocess.run(['/bin/busybox','mkdir','-p',str(TR)]);subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(TR)],check=True)
 try:
  if candidate:prog=H.install();H.control(True)
  Path('/proc/sys/kernel/bpf_stats_enabled').write_text('1')
  # Phase A: no tracing; per-task CPU, interrupts, softirqs, verdict program time.
  b=snapshot(candidate,prog)
  t0=time.monotonic();p=wrk(PHASE_SECONDS,'wrk-a');p.wait();elapsed=time.monotonic()-t0
  a=snapshot(candidate,prog)
  result['phaseA']=dict(seconds=elapsed,rc=p.returncode,cpu_jiffies_delta=[y-x for x,y in zip(b['cpu'],a['cpu'])],
   softirqs={k:[y-x for x,y in zip(b['soft'][k],a['soft'][k])] for k in a['soft'] if k in b['soft']},
   interrupts={k:sum(y-x for x,y in zip(b['irq'].get(k,[0]*len(v)),v)) for k,v in a['irq'].items()},
   tasks=aggregate(b['tasks'],a['tasks']))
  if candidate:
   result['phaseA']['proxy_deltas']=[{k:a['proxy']['directions'][d][k]-b['proxy']['directions'][d][k] for k in a['proxy']['directions'][d]} for d in range(2)]
   result['phaseA']['verdict_prog']={k:a['prog'][k]-b['prog'][k] for k in a['prog']}
   result['phaseA']['proxy_counters']={k:a['proxy'][k] for k in('captured','promoted','refused','eof','pending_eof','residual_eof')}
  # Phase B: kprobe hit counts and a tracefs window.
  wr('tracing_on','0');wr('events/enable','0');wr('trace','');wr('buffer_size_kb','65536')
  result['probes']=probes()
  ev={}
  for e in EVENTS:
   try:
    if e in FILTERS:wr('events/%s/filter'%e,FILTERS[e])
    wr('events/%s/enable'%e,'1');ev[e]='ok'
   except OSError as err:ev[e]=repr(err)
  result['events']=ev
  # Stack of every wakeup of a haproxy task (diagnostic).
  try:
   wr('events/sched/sched_wakeup/trigger','stacktrace if comm == "haproxy"')
   result['wakeup_stack_trigger']='ok'
  except OSError as err:result['wakeup_stack_trigger']=repr(err)
  profile0=(TR/'kprobe_profile').read_text()
  p=wrk(PHASE_SECONDS,'wrk-b');time.sleep(3);t1=time.monotonic();wr('tracing_on','1');time.sleep(WINDOW);wr('tracing_on','0')
  result['window_seconds']=time.monotonic()-t1
  profile1=(TR/'kprobe_profile').read_text()
  p.wait();result['phaseB_rc']=p.returncode
  text=(TR/'trace').read_text()
  with gzip.open(OUT/'window.trace.gz','wt')as g:g.write(text)
  result['trace_lines']=text.count('\n')
  (OUT/'kprobe-profile-after.txt').write_text(profile1);(OUT/'kprobe-profile-before.txt').write_text(profile0)
  result['returncode']=0
 except Exception as e:
  import traceback;result['error']=repr(e);(OUT/'perf-error.txt').write_text(traceback.format_exc())
 finally:
  try:
   if candidate:H.control(False)
  except Exception:pass
  (OUT/'perf-result.json').write_text(json.dumps(result,indent=1)+'\n')
 sys.exit(result.get('returncode',1))
main()
