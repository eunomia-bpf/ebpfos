"""Per-task syscall shortcut: one five-pair GET/SET cohort through the existing guest."""
import argparse,csv,gzip,io,json,statistics,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from experiments.perf.attribution.applications import SETUP,application_files,python_runtime_files,runtime_dependencies
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
HERE=Path(__file__).resolve().parent

def prepare(a,arm,out):
 out.mkdir(parents=True,exist_ok=True)
 files=application_files(Path('/workspaces/store/apps/static'),('redis',),'postgres')
 files.update(python_runtime_files());files['guest-shortcut.py']=HERE/'guest-shortcut.py'
 if arm=='candidate':
  files.update({'switch/'+name:Path(path) for name,path in json.loads((a.package/'files.json').read_text()).items()})
  loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader
  files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
 mode='preflight' if a.preflight else 'cohort'
 run='/usr/bin/python3.12 /guest-shortcut.py '+arm+' '+mode
 if arm=='candidate':run='/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/redis /switch/image.tsv -- '+run
 script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /sys/fs/bpf /tmp/redis
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/redis
/usr/bin/python3.12 /guest-shortcut.py peer > /output/peer.stdout 2>/output/peer.stderr &
peer_pid=$!
for attempt in $($bb seq 1 100); do
 if [ -f /output/peer-ready ]; then break; fi
 $bb sleep 0.05
done
[ -f /output/peer-ready ]
echo before-publication > /output/phase
/usr/bin/python3.12 /guest-shortcut.py peer-client > /output/peer-client.stdout 2>/output/peer-client.stderr &
peer_client_pid=$!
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
/usr/bin/python3.12 /guest-shortcut.py seed > /output/seed.stdout 2>/output/seed.stderr
set +e
"""+run+" > /output/controller.stdout 2>/output/controller.stderr\n"+"""
status=$?
echo "$status" > /output/controller.rc
/usr/bin/python3.12 /guest-shortcut.py post > /output/post.stdout 2>/output/post.stderr
post_status=$?
echo "$post_status" > /output/post.rc
$bb touch /output/peer-stop
wait "$peer_client_pid"
peer_client_status=$?
echo "$peer_client_status" > /output/peer-client.rc
$bb kill "$peer_pid"
if [ "$post_status" != 0 ] || [ "$peer_client_status" != 0 ]; then status=1; fi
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
 row=dict(arm=arm,out=str(out),preflight=a.preflight)
 try:
  execute(a.tree,out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),30,files,script,timeout_seconds=600)
  data=read(out,'shortcut-result.json');row['result']=json.loads(data) if data else None
  pub=read(out,'publication.json');row['publication']=json.loads(pub) if pub else None
  row['controller_rc']=read(out,'controller.rc');row['complete']=read(out,'complete')
  text=read(out,'redis.csv')
  if text:
   for r in csv.DictReader(io.StringIO(text)):
    if r.get('test') in ['GET','SET']:
     op=r['test'].lower();row[op+'_rps']=float(r['rps']);row[op+'_p99_ms']=float(r['p99_latency_ms'])
  row['contention']=json.loads((out/'contention.json').read_text()) if (out/'contention.json').exists() else None
  row['after_withdraw']=json.loads(read(out,'after-withdraw.json') or 'null')
  row['post_rc']=read(out,'post.rc')
  row['peer']=json.loads(read(out,'peer-traffic.json') or 'null')
  row['peer_server']=json.loads(read(out,'peer-server.json') or 'null')
  row['fd_probe']=json.loads(read(out,'fd-probe.json') or 'null')
 except Exception as e:
  import traceback
  row['execution_error']=repr(e)
  (out/'execution-error.txt').write_text(traceback.format_exc())
 (out/'result.json').write_text(json.dumps(row,indent=2)+'\n')
 print(json.dumps({k:row.get(k) for k in ['arm','out','get_rps','get_p99_ms','execution_error']}),flush=True)
 return row
def valid(row):
 r=row.get('result')or{};s=r.get('snapshot')or{}
 if (row.get('controller_rc')or'').strip()!='0' or (row.get('complete')or'').strip()!='0' or (row.get('post_rc')or'').strip()!='0':return False
 if r.get('returncode')!=0 or s.get('entries')!=100000 or s.get('value_mismatches')!=0 or not s.get('binary_intact') or s!=row.get('after_withdraw'):return False
 peer=row.get('peer')or{};phases=peer.get('phases')or{}
 if any((phases.get(x)or{}).get('requests',0)==0 for x in ['before-publication','live','after-withdraw']):return False
 if any(x['errors']or x['byte_mismatches']for x in phases.values()):return False
 if '/redis' in (row.get('peer_server')or{}).get('cgroup','/redis'):return False
 if row.get('arm')=='candidate':
  p=row.get('publication')or{}
  if p.get('returncode')!=0 or p.get('publication_error')!=0 or p.get('restoration_error')!=0:return False
  if p.get('linked_entries')!=2 or p.get('restored_entries')!=2 or sum(p.get('loaded_programs',{}).values())!=2:return False
 return all(row.get(op+'_rps')is not None for op in ['get','set'])
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--tree',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--arm',choices=['control','candidate'],default='candidate');p.add_argument('--cohort',action='store_true');p.add_argument('--prepare-only',action='store_true');p.set_defaults(preflight=False);a=p.parse_args()
 if not a.cohort:
  row=run_arm(a,a.arm,a.out)
  if not a.prepare_only and not valid(row):raise SystemExit(1)
  return
 rows=[];pairs=[];a.out.mkdir(parents=True,exist_ok=True)
 for pair in range(5):
  arms={}
  for arm in (['control','candidate']if pair%2==0 else['candidate','control']):
   row=run_arm(a,arm,a.out/('pair-%02d-%s'%(pair,arm)));row['pair']=pair;rows.append(row);arms[arm]=row
   (a.out/'arms.json').write_text(json.dumps(rows,indent=2)+'\n')
  c,u=arms['candidate'],arms['control'];d=dict(pair=pair,valid=valid(c)and valid(u))
  for op in ['get','set']:
   for metric in ['rps','p99_ms']:
    k=op+'_'+metric;d[k+'_delta']=c[k]-u[k] if k in c and k in u else None
  pairs.append(d)
 complete=all(x['valid']for x in pairs);r=dict(pairs=pairs,complete=complete)
 for op in ['get','set']:
  for metric in ['rps','p99_ms']:
   k=op+'_'+metric+'_delta';r['median_'+k]=statistics.median(x[k]for x in pairs)if complete else None
  r[op+'_decision']=('keep'if r['median_'+op+'_rps_delta']>0 else'withdraw')if complete else'incomplete'
 r['decision']=r['get_decision']if r['get_decision']==r['set_decision']else'mixed'
 (a.out/'cohort-result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
 if not complete:raise SystemExit(1)
if __name__=='__main__':main()
