"""Receive-callback finite preflight and GET-only five-pair cohort through the existing guest."""
import argparse,csv,gzip,io,json,statistics,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from tools.eval.workloads.applications import SETUP,application_files,python_runtime_files,runtime_dependencies
from tools.eval.workloads.realtime import execute
from tools.toolchain import HOME
HERE=ROOT/'tools/eval/workloads/tcp_receive_inputs'

def prepare(a,arm,out):
 out.mkdir(parents=True,exist_ok=True)
 files=application_files(Path('/workspaces/store/apps/static'),('redis',),'postgres')
 files.update(python_runtime_files());files['guest-get.py']=ROOT/'tools/eval/workloads/tcp_receive_guest.py'
 if arm=='candidate':
  files.update({'switch/'+name:Path(path) for name,path in json.loads((a.package/'files.json').read_text()).items()})
  loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader
  files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
 mode='sweep' if a.sweep else 'preflight' if a.preflight else 'cohort'
 run='/usr/bin/python3.12 /guest-get.py '+arm+' '+mode+' connections=%d'%a.connections
 if arm=='candidate':
  tiers={row.split('	')[3] for row in (a.package/'image.tsv').read_text().splitlines()}
  normal_option='--load-verified-tiers ' if 'verified' in tiers and tiers<={'verified','trusted'} else ''
  run='/usr/local/bin/image-link --result /output/publication.json --jit-metadata '+normal_option+'--cgroup /sys/fs/cgroup/redis /switch/image.tsv -- '+run
 script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /sys/fs/bpf /tmp/redis
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/redis
$bb sh -c 'echo 0 > /sys/fs/cgroup/redis/cgroup.procs; exec redis-server --bind 127.0.0.1 --port 6379 --save "" --appendonly no --daemonize yes --pidfile /tmp/redis/server.pid --dir /tmp/redis --io-threads 4 --io-threads-do-reads yes'
for attempt in $($bb seq 1 100); do
 if redis-cli ping > /output/redis.ready 2>/output/redis-ready.stderr; then break; fi
 $bb sleep 0.05
done
$bb grep -qx PONG /output/redis.ready
redis-server --version > /output/redis.version
$bb cat /sys/fs/cgroup/redis/cgroup.procs > /output/redis-server-pids
for pid in $($bb cat /output/redis-server-pids); do $bb cat /proc/$pid/cgroup; done > /output/redis-server-cgroups
redis-benchmark -h 127.0.0.1 -p 6379 --threads 4 --seed 42 -t set,get -n 100000 -c 32 -r 100000 -d 256 --csv > /output/redis-warm.csv 2>/output/redis-warm.stderr
/usr/bin/python3.12 /guest-get.py seed > /output/seed.stdout 2>/output/seed.stderr
set +e
"""+run+" > /output/controller.stdout 2>/output/controller.stderr\n"+"""
status=$?
echo "$status" > /output/controller.rc
redis-cli shutdown nosave > /output/outer-shutdown.stdout 2>/output/outer-shutdown.stderr || :
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
"""
 subprocess.run(['sh','-n'],input=script,text=True,check=True)
 (out/'launch.sh').write_text(script)
 (out/'prepared.json').write_text(json.dumps(dict(arm=arm,preflight=a.preflight,tree=str(a.tree),package=str(a.package) if arm=='candidate' else None,guest_memory_mib=2048,cpus=4,host_cpus=[0,1,2,3],files={k:str(v) for k,v in files.items()}),indent=2)+'\n')
 return files,script

def read(out,name):
 p=out/'run'/(name+'.gz');return gzip.open(p,'rt').read() if p.exists() else None

def run_arm(a,arm,out):
 files,script=prepare(a,arm,out)
 if a.prepare_only:return dict(arm=arm,status='prepared')
 row=dict(arm=arm,out=str(out),preflight=a.preflight,package=str(a.package)if arm=='candidate'else None)
 try:
  execute(a.tree,out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,reserve_mib=10*1024),30,files,script,timeout_seconds=600)
  data=read(out,'get-result.json');row['result']=json.loads(data) if data else None
  sweep=read(out,'sweep-result.json');row['sweep']=json.loads(sweep) if sweep else None
  pub=read(out,'publication.json');row['publication']=json.loads(pub) if pub else None
  row['controller_rc']=read(out,'controller.rc');row['complete']=read(out,'complete')
  text=read(out,'redis.csv')
  if text:
   for r in csv.DictReader(io.StringIO(text)):
    if r.get('test')=='GET':row.update(get_rps=float(r['rps']),get_p50_ms=float(r['p50_latency_ms']),get_p99_ms=float(r['p99_latency_ms']))
  row['contention']=json.loads((out/'contention.json').read_text()) if (out/'contention.json').exists() else None
  row['redis_shutdown']=json.loads(read(out,'redis-shutdown.json') or 'null')
  row['shutdown_drain']=json.loads(read(out,'shutdown-drain.json') or 'null')
  states=json.loads(read(out,'socket-after-shutdown.json') or 'null')
  row['remaining_socket_entries']=len(states) if states is not None else None
 except Exception as e:
  import traceback
  row['execution_error']=repr(e)
  (out/'execution-error.txt').write_text(traceback.format_exc())
 (out/'result.json').write_text(json.dumps(row,indent=2)+'\n')
 print(json.dumps({k:row.get(k) for k in ['arm','out','get_rps','get_p99_ms','execution_error']}),flush=True)
 return row

def valid(row):
 r=row.get('result') or {}
 if (row.get('controller_rc') or '').strip()!='0' or r.get('returncode')!=0 or r.get('integrity_mismatches')!=0:return False
 if row.get('arm')=='candidate':
  p=row.get('publication') or {}
  if p.get('returncode')!=0 or p.get('publication_error')!=0 or p.get('restoration_error')!=0:return False
  if p.get('linked_entries')!=2 or p.get('restored_entries')!=2:return False
  if sum(p.get('loaded_programs',{}).values())!=2:return False
 return bool(r.get('preflight')) or row.get('get_rps') is not None

def main():
 import argparse,statistics
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--tree',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--resume',action='store_true',help='resume uncompleted arms after the named callback ownership bug');p.add_argument('--arm',choices=['control','candidate'],default='candidate');p.add_argument('--connections',type=int,default=32,help='redis-benchmark -c');p.add_argument('--pairs',type=int,default=5);p.add_argument('--sweep',action='store_true',help='Native-only client concurrency sweep of Redis GET');p.add_argument('--preflight',action='store_true');p.add_argument('--cohort',action='store_true');p.add_argument('--prepare-only',action='store_true');a=p.parse_args()
 if a.sweep:
  row=run_arm(a,'control',a.out)
  if not a.prepare_only and not row.get('sweep'):raise SystemExit(1)
  return
 if not a.cohort:
  row=run_arm(a,a.arm,a.out)
  if not a.prepare_only and not valid(row):raise SystemExit(1)
  return
 rows=[];pairs=[];a.out.mkdir(parents=True,exist_ok=True)
 retained=json.loads((a.out/'arms.json').read_text()) if a.resume and (a.out/'arms.json').exists() else []
 for pair in range(a.pairs):
  order=['control','candidate'] if pair%2==0 else ['candidate','control'];arms={}
  for arm in order:
   prior=next((x for x in retained if x.get('pair')==pair and x['arm']==arm and valid(x) and (arm=='control' or (x.get('package')==str(a.package) and x.get('remaining_socket_entries')==0))),None)
   if prior is not None:
    row=prior
   else:
    out=a.out/('pair-%02d-%s'%(pair,arm));retry=0
    while out.exists():
     if not a.resume:raise FileExistsError(out)
     retry+=1;out=a.out/('pair-%02d-%s-closure%d'%(pair,arm,retry))
    row=run_arm(a,arm,out)
   row['pair']=pair;rows.append(row);arms[arm]=row
   (a.out/'arms.json').write_text(json.dumps(rows,indent=2)+'\n')
  c,u=arms['candidate'],arms['control']
  pairs.append(dict(pair=pair,valid=valid(c) and valid(u),throughput_delta=c['get_rps']-u['get_rps'] if 'get_rps' in c and 'get_rps' in u else None,p99_delta_ms=c['get_p99_ms']-u['get_p99_ms'] if 'get_p99_ms' in c and 'get_p99_ms' in u else None))
 complete=all(x['valid'] for x in pairs)
 r=dict(pairs=pairs,complete=complete,median_throughput_delta=statistics.median(x['throughput_delta'] for x in pairs) if complete else None,median_p99_delta_ms=statistics.median(x['p99_delta_ms'] for x in pairs) if complete else None)
 r['decision']=('keep' if r['median_throughput_delta']>0 else 'withdraw') if complete else 'incomplete'
 (a.out/'cohort-result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
 if not complete:raise SystemExit(1)
if __name__=='__main__':main()
