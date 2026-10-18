#!/usr/bin/env python3
"""Reprice one retained memory policy with measured known loop costs."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/crypto-cost-aware-current.json'
ARCHIVE=ROOT/'results/wk-crypto-agent-20261018T022619Z/replay-inputs.zip'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
def now():return time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
def pack(p,b):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b if isinstance(b,bytes)else json.dumps(b).encode(),mtime=0))
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def command(raw,label,args):
 argv=list(map(str,args));start=now();q=subprocess.run(argv,cwd=ROOT,capture_output=True);elapsed=now()-start
 pack(raw/(label+'.json.gz'),json.dumps(dict(argv=argv,rc=q.returncode,wall_ns=elapsed,clock='CLOCK_MONOTONIC_RAW')).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return elapsed

def prepare():
 from datetime import datetime,timezone
 assert not STATE.exists(),'preserve the first actual attempt'
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-crypto-cost-aware-'+stamp);build=ROOT/'.build/wk-whole-kernel/scoped'/raw.name
 raw.mkdir();build.mkdir(parents=True);s=dict(raw=str(raw),build=str(build),image=str(IMAGE),revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),phase='host preparation; no KVM claim');STATE.write_text(json.dumps(s))
 with(HERE/'analysis.md').open('a')as f:f.write('\nRaw:`'+str(raw.relative_to(ROOT))+'/`. Existing source bodies/client are reused byte for byte;only the changed cost-aware controller is compiled. The shared SDK/runtime closure stays frozen with its original source.\n')
 begin=now();restored=[]
 selected={'manager.o','observer.o','v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','site.json','sample-plan.json','crypto-client'}
 with zipfile.ZipFile(ARCHIVE)as z:
  for info in z.infolist():
   name=info.filename
   if not(name.startswith(('source/','sdk/','inputs/'))or name in selected):continue
   data=z.read(name);p=build/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);p.chmod((info.external_attr>>16)&0o777 or 0o644);restored.append(dict(member=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),reused=True))
 (build/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes());sdk=build/'sdk';source=build/'source/experiments/rt-live'
 includes=['-I'+str(sdk/'kernel-source'/d)for d in ['include/uapi','tools/include','tools/lib']]
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 args=['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=16','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),build/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd']
 command(raw,'controller-build',args+['-o',build/'controller']);command(raw,'counted-controller-build',args+['-DWK_APPLICATION_COUNTS','-o',build/'controller-counted'])
 end=now();s.update(setup_ns=end-begin,setup_clock='CLOCK_MONOTONIC_RAW',phase='controllers prepared; fresh counted preflights required');STATE.write_text(json.dumps(s));pack(raw/'setup.json.gz',dict(begin_raw_ns=begin,end_raw_ns=end,elapsed_ns=end-begin,clock='CLOCK_MONOTONIC_RAW',scope='consumed archive restoration and two changed controller builds; excludes historical source/client/image construction and evidence packaging'))
 # This actual image binding prevents the observed final-unit image mixup.
 assert hashlib.sha256(IMAGE.read_bytes()).hexdigest()=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
 table('setup',[dict(metric=k,value=v)for k,v in dict(measured_setup_ns=s['setup_ns'],clock=s['setup_clock'],setup_shares=4,counted_preflight_shares_per_stratum=2,source_body_compilations=0,new_controller_compilations=2,canonical_copies=0,future_jobs_per_priced_decision=100).items()]);table('reused-inputs',restored)
 table('inputs',[dict(role=role,path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)for role,p in [('machine image',IMAGE),('original retained body',build/'v0.o'),('proposal retained body',build/'v1.o'),('unchanged crypto client',build/'crypto-client'),('cost-aware controller',build/'controller'),('counted controller',build/'controller-counted')]])
 print(json.dumps(s),flush=True)

def run(target,arm):
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build']);label=target+'-'+arm;assert not(raw/'kvm'/label).exists(),'retain actual attempts'
 setup_share=preflight_share=0
 if arm in ['forward','reverse']:
  b=raw/'kvm'/(target+'-counted');assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0
  windows=list(csv.DictReader(gzip.decompress((b/'application-counts.csv.gz').read_bytes()).decode().splitlines()))
  for v in [1,2]:
   rows=[r for r in windows if int(r['active_version'])==v];assert len(rows)==2
   if target=='unlocked':assert all(int(r['original_calls'if v==1 else'proposed_calls'])>0 for r in rows)
  attempt=json.loads(gzip.decompress((raw/(target+'-counted-attempt.json.gz')).read_bytes()));setup_share=(s['setup_ns']+3)//4;preflight_share=(attempt['host_guest_wall_ns']+1)//2
 known=setup_share+preflight_share;cost=build/(label+'-known-cost.ns');cost.write_text(str(known)+'\n');budget=dict(arm=label,setup_share_ns=setup_share,preflight_share_ns=preflight_share,known_cost_ns=known,clock='CLOCK_MONOTONIC_RAW',scope='shared measured setup/4 plus this stratum fresh preflight host wall/2; other historical/boot costs excluded');pack(raw/(label+'-budget.json.gz'),budget)
 sys.path.insert(0,str(build/'source/experiments/rt-live'));from component_run import guest
 files={n:build/n for n in ['manager.o','observer.o','v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','site.json','sample-plan.json','crypto-client']};files['controller']=build/('controller-counted'if arm=='counted'else'controller');files['known-cost.ns']=cost
 files.update({n:build/'inputs'/n for n in ['libsodium.so.23','libc.so.6','ld-linux-x86-64.so.2']})
 launch=f'/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller {target} '+('native'if arm=='native'else'counted'if arm=='counted'else'active')+' '+('reverse'if arm=='reverse'else'forward')+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 pack(raw/(label+'-launch.sh.gz'),launch.encode());start=now();guest(build/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(label+'-attempt.json.gz'),dict(target=target,arm=arm,controller_rc=rc,host_guest_wall_ns=now()-start,clock='CLOCK_MONOTONIC_RAW'));print(label,'rc',rc,flush=True)
 if rc!=0:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--target',choices=['unlocked','locked']);p.add_argument('--arm',choices=['native','counted','forward','reverse']);a=p.parse_args()
 if a.prepare:prepare()
 elif a.target and a.arm:run(a.target,a.arm)
 else:p.error('choose --prepare or target/arm')
