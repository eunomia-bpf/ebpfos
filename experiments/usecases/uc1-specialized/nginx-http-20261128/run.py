"""Receive-callback finite preflight and nginx HTTP five-pair cohort through the existing guest."""
import argparse,csv,gzip,io,json,re,statistics,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from experiments.perf.attribution.applications import SETUP,NGINX,application_files,python_runtime_files,runtime_dependencies
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
HERE=Path(__file__).resolve().parent

def prepare(a,arm,out):
 out.mkdir(parents=True,exist_ok=True)
 files=application_files(Path('/workspaces/store/apps/static'),('nginx',),'postgres')
 files.update(python_runtime_files());files['guest-run.py']=HERE/'guest-run.py';files['guest_http.py']=HERE/'guest-http.py'
 files['redis_bpf.py']=ROOT/'experiments/usecases/uc1-specialized/redis-tcp-20261127/receive-path/guest-get.py'
 if arm=='candidate':
  files.update({'switch/'+name:Path(path) for name,path in json.loads((a.package/'files.json').read_text()).items()})
  loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader
  files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
 mode='preflight' if a.preflight else 'cohort'
 run='/usr/bin/python3.12 /guest-run.py '+arm+' '+mode+(' request-classes'if a.request_classes else'')
 if arm=='candidate':run='/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/nginx /switch/image.tsv -- '+run
 config=NGINX.split('wrk --latency',1)[0].replace('nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf\n',"$bb sh -c 'echo 0 > /sys/fs/cgroup/nginx/cgroup.procs; exec nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf'\n")
 if a.request_classes:
  config+="/usr/bin/python3.12 -c 'from pathlib import Path; Path(\"/tmp/nginx/html/other.dat\").write_bytes(bytes(range(256))*32)'\n"
 script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /sys/fs/bpf
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/nginx
"""+config+"""
wrk --latency -t4 -c32 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>/output/nginx-warm.stderr
$bb cat /sys/fs/cgroup/nginx/cgroup.procs > /output/nginx-pids
for pid in $($bb cat /output/nginx-pids); do $bb cat /proc/$pid/cgroup; done > /output/nginx-cgroups
set +e
"""+run+" > /output/controller.stdout 2>/output/controller.stderr\n"+"""
status=$?
echo "$status" > /output/controller.rc
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit > /output/outer-shutdown.stdout 2>/output/outer-shutdown.stderr || :
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
"""
 if a.request_classes:
  warm='wrk --latency -t4 -c32 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>/output/nginx-warm.stderr'
  script=script.replace(warm,'wrk --latency -t2 -c16 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>/output/nginx-warm.stderr &\nwarm_selected=$!\nwrk --latency -t2 -c16 -d5s http://127.0.0.1:8080/other.dat > /output/nginx-other-warm.txt 2>/output/nginx-other-warm.stderr &\nwarm_other=$!\nwait "$warm_selected"\nwait "$warm_other"')
  quit='nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit > /output/outer-shutdown.stdout 2>/output/outer-shutdown.stderr || :'
  script=script.replace(quit,'/usr/bin/python3.12 /guest-run.py after-restore > /output/after-withdraw.stdout 2>/output/after-withdraw.stderr\npost_status=$?\nif [ "$post_status" -ne 0 ]; then status=$post_status; fi')
 subprocess.run(['sh','-n'],input=script,text=True,check=True)
 (out/'launch.sh').write_text(script)
 (out/'prepared.json').write_text(json.dumps(dict(arm=arm,preflight=a.preflight,request_classes=a.request_classes,tree=str(a.tree),package=str(a.package) if arm=='candidate' else None,guest_memory_mib=2048,cpus=4,host_cpus=[0,1,2,3],files={k:str(v) for k,v in files.items()}),indent=2)+'\n')
 return files,script

def read(out,name):
 p=out/'run'/(name+'.gz');return gzip.open(p,'rt').read() if p.exists() else None

def run_arm(a,arm,out):
 files,script=prepare(a,arm,out)
 if a.prepare_only:return dict(arm=arm,status='prepared')
 row=dict(arm=arm,out=str(out),preflight=a.preflight,package=str(a.package)if arm=='candidate'else None)
 try:
  execute(a.tree,out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),30,files,script,timeout_seconds=600)
  data=read(out,'http-result.json');row['result']=json.loads(data) if data else None
  pub=read(out,'publication.json');row['publication']=json.loads(pub) if pub else None
  row['controller_rc']=read(out,'controller.rc');row['complete']=read(out,'complete')
  text=read(out,'nginx.txt')
  if text:
   rps=re.search(r'Requests/sec:\s+([\d.]+)',text);tail=re.search(r'^\s*99%\s+([\d.]+)(us|ms|s)',text,re.M)
   if rps:row['http_rps']=float(rps[1])
   if tail:row['http_p99_ms']=float(tail[1])*{'us':.001,'ms':1,'s':1000}[tail[2]]
   row['socket_errors']=re.findall(r'Socket errors:.*',text);row['http_errors']=re.findall(r'Non-2xx or 3xx responses:.*',text)
  other=read(out,'nginx-other.txt')
  if other:
   rps=re.search(r'Requests/sec:\s+([\d.]+)',other);tail=re.search(r'^\s*99%\s+([\d.]+)(us|ms|s)',other,re.M)
   if rps:row['other_http_rps']=float(rps[1])
   if tail:row['other_http_p99_ms']=float(tail[1])*{'us':.001,'ms':1,'s':1000}[tail[2]]
   row['other_socket_errors']=re.findall(r'Socket errors:.*',other);row['other_http_errors']=re.findall(r'Non-2xx or 3xx responses:.*',other)
  row['contention']=json.loads((out/'contention.json').read_text()) if (out/'contention.json').exists() else None
  row['shutdown_drain']=json.loads(read(out,'shutdown-drain.json') or 'null')
  row['remaining_socket_entries']=(row.get('result') or {}).get('shutdown_drain',{}).get('socket_entries')
 except Exception as e:
  import traceback
  row['execution_error']=repr(e)
  (out/'execution-error.txt').write_text(traceback.format_exc())
 (out/'result.json').write_text(json.dumps(row,indent=2)+'\n')
 print(json.dumps({k:row.get(k) for k in ['arm','out','http_rps','http_p99_ms','execution_error']}),flush=True)
 return row

def valid(row):
 r=row.get('result') or {}
 if (row.get('controller_rc') or '').strip()!='0' or r.get('returncode')!=0 or r.get('integrity_mismatches')!=0:return False
 if r.get('request_classes') and row.get('other_http_rps') is None:return False
 if row.get('arm')=='candidate':
  p=row.get('publication') or {}
  if p.get('returncode')!=0 or p.get('publication_error')!=0 or p.get('restoration_error')!=0:return False
  if p.get('linked_entries')!=2 or p.get('restored_entries')!=2:return False
  if sum(p.get('loaded_programs',{}).values())!=2:return False
 if r.get('shutdown_returncode')!=0 or row.get('remaining_socket_entries')!=0 or r.get('shutdown_drain',{}).get('running_pids')!=[]:return False
 return bool(r.get('preflight')) or row.get('http_rps') is not None

def main():
 import argparse,statistics
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--tree',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--request-classes',action='store_true',help='compare selected and other HTTP classes with the same total4threads/32connections');p.add_argument('--resume',action='store_true',help='resume uncompleted arms only after an explicitly recorded named bug');p.add_argument('--arm',choices=['control','candidate'],default='candidate');p.add_argument('--preflight',action='store_true');p.add_argument('--cohort',action='store_true');p.add_argument('--prepare-only',action='store_true');a=p.parse_args()
 if not a.cohort:
  row=run_arm(a,a.arm,a.out)
  if not a.prepare_only and not valid(row):raise SystemExit(1)
  return
 rows=[];pairs=[];a.out.mkdir(parents=True,exist_ok=True)
 retained=json.loads((a.out/'arms.json').read_text()) if a.resume and (a.out/'arms.json').exists() else []
 for pair in range(5):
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
  pairs.append(dict(pair=pair,valid=valid(c) and valid(u),throughput_delta=c['http_rps']-u['http_rps'] if 'http_rps' in c and 'http_rps' in u else None,p99_delta_ms=c['http_p99_ms']-u['http_p99_ms'] if 'http_p99_ms' in c and 'http_p99_ms' in u else None,other_throughput_delta=c['other_http_rps']-u['other_http_rps'] if 'other_http_rps' in c and 'other_http_rps' in u else None,other_p99_delta_ms=c['other_http_p99_ms']-u['other_http_p99_ms'] if 'other_http_p99_ms' in c and 'other_http_p99_ms' in u else None))
 complete=all(x['valid'] for x in pairs)
 r=dict(pairs=pairs,complete=complete,median_throughput_delta=statistics.median(x['throughput_delta'] for x in pairs) if complete else None,median_p99_delta_ms=statistics.median(x['p99_delta_ms'] for x in pairs) if complete else None)
 if a.request_classes:
  r['median_other_throughput_delta']=statistics.median(x['other_throughput_delta']for x in pairs)if complete else None
  r['median_other_p99_delta_ms']=statistics.median(x['other_p99_delta_ms']for x in pairs)if complete else None
 r['decision']=('keep' if r['median_throughput_delta']>0 else 'withdraw') if complete else 'incomplete'
 (a.out/'cohort-result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
 if not complete:raise SystemExit(1)
if __name__=='__main__':main()
