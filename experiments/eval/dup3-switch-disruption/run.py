#!/usr/bin/env python3
"""Measure observed peer-work disruption around real existing-entry switches."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-dup3-switch-disruption-current';STATE=ROOT/'.build/wk-whole-kernel/dup3-switch-disruption-current.json'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
FOUNDATION=ROOT/'results/wk-dup3-direct-cost-20261018T033645Z/replay-inputs.zip'
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b if isinstance(b,bytes)else json.dumps(b).encode(),mtime=0))
def command(raw,label,args):
 args=list(map(str,args));start=time.monotonic_ns();q=subprocess.run(args,capture_output=True);elapsed=time.monotonic_ns()-start
 pack(raw/(label+'.json.gz'),json.dumps(dict(argv=args,rc=q.returncode,wall_ns=elapsed)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-5000:])
 return q,elapsed
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def archive(raw):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(BUILD.rglob('*')):
   if p.is_file()and 'guests'not in p.parts and '__pycache__'not in p.parts:
    assert p.name not in ['vmlinux','bzImage'];z.write(p,str(p.relative_to(BUILD)))
  for p in HERE.iterdir():
   if p.suffix in ['.py','.cpp']:z.write(p,'readers/'+p.name)
def prepare():
 assert not STATE.exists()and not BUILD.exists(),'preserve actual attempt'
 raw=ROOT/'results'/('wk-dup3-switch-disruption-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir();BUILD.mkdir()
 state=dict(raw=str(raw),build=str(BUILD),image=str(IMAGE),revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),phase='host preparation; zero KVM claims');STATE.write_text(json.dumps(state))
 with zipfile.ZipFile(FOUNDATION)as z:
  for n in z.namelist():
   if n.startswith(('sdk/','source/'))or n in ['component.o','derived.bc','fields.tsv','manager.o','task-manager.o','observer.o','global-observer.o','site.json','task-components.json','sample-plan.json','entry-abi','entry-points']:
    p=BUILD/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
    if n in ['entry-abi','entry-points']:p.chmod(0o755)
 (BUILD/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes());sdk=BUILD/'sdk';source=BUILD/'source/experiments/rt-live'
 includes=['-I'+str(sdk/'kernel-source'/d)for d in ['include/uapi','tools/include','tools/lib']];libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 command(raw,'controller-build',['clang++-18','-static','-O2','-std=c++17','-pthread','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=16','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',BUILD/'controller'])
 # Re-read the native site on the actual borrowed execution image.
 (BUILD/'members').write_text('__x64_sys_dup3\n');command(raw,'entry-abi',[BUILD/'entry-abi',BUILD/'derived.bc',IMAGE.with_name('vmlinux'),BUILD/'members',BUILD/'abi.json'])
 q,_=command(raw,'entry-site',[BUILD/'entry-points',IMAGE.with_name('vmlinux'),BUILD/'abi.json',BUILD/'component.o']);site=json.loads(q.stdout);assert len(site['entries'])==1 and site['entries'][0]['status']=='prepared';(BUILD/'site.json').write_bytes(q.stdout)
 table('inputs',[dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for role,p in [('kernel',IMAGE),('unchanged_object',BUILD/'component.o'),('derived_IR',BUILD/'derived.bc'),('authority',BUILD/'fields.tsv'),('controller',BUILD/'controller')]])
 table('preparation',[dict(function='__x64_sys_dup3',already_linked=1,original_compilations=0,emissions=0,canonical_copies=0,new_KVM_runs=0,retirement_contract='old graphs deliberately retained; no reclamation claim')])
 with(HERE/'analysis.md').open('a')as f:f.write('\nRaw:`'+str(raw.relative_to(ROOT))+'/`. Host preparation preserves the unchanged derived object/IR/authority and borrowed image. [Inputs](inputs.csv),[preparation](preparation.csv). KVM results pending.\n')
 pack(raw/'compiler-versions.gz',subprocess.check_output(['clang-18','--version']));archive(raw);state['phase']='prepared; counted direct engagement pending';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
def run(route,arm):
 state=json.loads(STATE.read_text());raw=Path(state['raw']);label=route+'-'+arm;assert not(raw/'kvm'/label).exists(),'retain actual attempts'
 if route!='native'and arm!='counted':
  b=raw/'kvm'/(route+'-counted');assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0
  rr=list(csv.DictReader(gzip.decompress((b/'window-counts.csv.gz').read_bytes()).decode().splitlines()))
  for r in rr:
   v=int(r['version']);assert int(r['original_calls'])==(int(r['units'])if v==1 else 0)and int(r['copy_calls'])==(int(r['units'])if v==2 else 0)
 sys.path.insert(0,str(BUILD/'source/experiments/rt-live'));from component_run import guest
 files={n:BUILD/n for n in ['controller','manager.o','task-manager.o','observer.o','global-observer.o','component.o','fields.tsv','site.json','task-components.json','sample-plan.json']}
 launch=f'/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller {route} {arm} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n';pack(raw/(label+'-launch.sh.gz'),launch.encode());start=time.monotonic_ns();guest(BUILD/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(label+'-attempt.json.gz'),dict(route=route,arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-start));print(label,'rc',rc,flush=True)
 if rc!=0:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--resume-host',action='store_true');p.add_argument('--route',choices=['native','direct']);p.add_argument('--arm',choices=['native','counted','forward','reverse']);a=p.parse_args()
 if a.prepare or a.resume_host:prepare()
 elif a.route and a.arm:run(a.route,a.arm)
 else:p.error('choose preparation or route/arm')
