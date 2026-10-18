#!/usr/bin/env python3
"""Price the unchanged already-linked exit components through real task views."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/helper-exit-costs-current.json'
IMAGE=ROOT/'results/rt-file-growth-20261018-01/execution-image/bzImage'
FOUNDATION=ROOT/'results/wk-exit-costs-20261018T064515Z/replay-inputs.zip'
def pack(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(x if isinstance(x,bytes)else json.dumps(x).encode(),mtime=0))
def command(raw,label,argv):
 argv=list(map(str,argv));begin=time.monotonic_ns();q=subprocess.run(argv,capture_output=True);record=dict(argv=argv,rc=q.returncode,wall_ns=time.monotonic_ns()-begin,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'));pack(raw/(label+'.json.gz'),record)
 if q.returncode:raise RuntimeError(label+': '+record['stderr'][-4000:])
 return record

def table(name,a):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,list(a[0]),lineterminator='\n');w.writeheader();w.writerows(a)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def archive(s):
 w=Path(s['build']);raw=Path(s['raw'])
 # The standalone materializer consumes this CSV; freeze it before archiving.
 triples=[]
 for name in ['__x64_sys_exit','__x64_sys_exit_group']:
  for role,suffix in [('object','component.o'),('fields','fields.tsv'),('IR','component-final.bc')]:
   p=w/(name+'-'+suffix);data=p.read_bytes();triples.append(dict(function=name,role=role,member='build/'+p.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 table('retained-artifacts',triples)
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(w.rglob('*')):
   if p.is_file()and'guests'not in p.parts and'__pycache__'not in p.parts:z.write(p,'build/'+str(p.relative_to(w)))
  for p in HERE.iterdir():
   if p.suffix in ['.py','.cpp']or p.name in ['inputs.csv','retained-artifacts.csv']:z.write(p,'readers/'+p.name)
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:assert z.testzip()is None

def prepare():
 assert not STATE.exists(),'preserve prior actual attempt'
 tag='wk-helper-exit-costs-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/tag;w=ROOT/'.build/wk-whole-kernel/scoped'/tag;raw.mkdir();w.mkdir(parents=True)
 s=dict(raw=str(raw),build=str(w),image=str(IMAGE),revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),phase='host preparation; zero KVM claims');STATE.write_text(json.dumps(s))
 with zipfile.ZipFile(FOUNDATION)as z:
  for n in z.namelist():
   if n.startswith('build/sdk/')or n.startswith('build/source/')or n in ['build/task-manager.o','build/observer.o']:
    target=w/n.removeprefix('build/');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(n))
 # Freeze the measured generic client change alongside the retained SDK.
 (w/'source/experiments/rt-live/task_views_client.h').write_bytes((ROOT/'experiments/rt-live/task_views_client.h').read_bytes())
 manifest=[];inputs=[];triples=list(csv.DictReader((ROOT/'experiments/rt-live/file-exit-data/artifacts.csv').open()))
 for r in triples:
  p=ROOT/r['path'];name=p.parent.name;role=p.name;target=w/(name+'-'+role);target.write_bytes(p.read_bytes());assert hashlib.sha256(target.read_bytes()).hexdigest()==r['sha256'];inputs.append(dict(role=name+':'+role,path=str(p.relative_to(ROOT)),sha256=r['sha256'],bytes=p.stat().st_size))
 for version in range(2):manifest.append([dict(function=n,object='/'+n+'-component.o',fields='/'+n+'-fields.tsv')for n in ['__x64_sys_exit','__x64_sys_exit_group']])
 (w/'task-components.json').write_text(json.dumps(manifest));data=bytes((i*29+17)&255 for i in range(262144));(w/'expected-sha256').write_text(hashlib.sha256(data).hexdigest()+'\n');(w/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes())
 sdk=w/'sdk';source=w/'source/experiments/rt-live';inc=['-I'+str(sdk/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']];libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 command(raw,'controller-build',['clang++-18','-static','-O2','-std=c++17','-pthread','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=32','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include','-I'+str(source),w/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/'controller'])
 for role,p in [('borrowed_kernel',IMAGE),('controller',w/'controller'),('manager',w/'task-manager.o'),('observer',w/'observer.o')]:inputs.append(dict(role=role,path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size))
 table('inputs',inputs);table('preparation',[dict(function=n,already_linked=True,source_compilations=0,object_emissions=0,canonical_copies=0,new_KVM_calls=0)for n in ['__x64_sys_exit','__x64_sys_exit_group']]);s['phase']='prepared; counted engagement and native controls pending';STATE.write_text(json.dumps(s));archive(s)
 with(HERE/'analysis.md').open('a')as f:f.write('\nRaw: `'+str(raw.relative_to(ROOT))+'/`. [Actual inputs](inputs.csv),[preparation](preparation.csv). The exact objects,field tables andexecution image remain the RT file-exit inputs;the helper transport and measured controller are new. Host preparation adds0 source compilations and0 KVM calls.\n')
 print(json.dumps(s),flush=True)

def run(arm):
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw']);assert not(raw/'kvm'/arm).exists(),'retain actual attempts'
 guest_arm='helper-counted'if arm=='helper-counted-retry'else arm
 if arm in ['forward','reverse','helper-forward','helper-reverse']:
  for p in ['helper-counted-retry','native']:assert int(gzip.decompress((raw/'kvm'/p/'controller.rc.gz').read_bytes()))==0
 sys.path.insert(0,str(w/'source/experiments/rt-live'));from component_run import guest
 files={n:w/n for n in ['controller','task-manager.o','observer.o','task-components.json','expected-sha256','__x64_sys_exit-component.o','__x64_sys_exit-fields.tsv','__x64_sys_exit_group-component.o','__x64_sys_exit_group-fields.tsv']}
 launch=f'/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller {guest_arm} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n';pack(raw/(arm+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns();guest(w/'guests'/arm,raw/'kvm',IMAGE,files,launch,arm,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/arm/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(arm+'-attempt.json.gz'),dict(arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-begin));print(arm,'rc',rc,flush=True)
 if rc!=0:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','helper-counted','helper-counted-retry','native','forward','reverse','helper-forward','helper-reverse','archive']);a=p.parse_args()
 if a.step=='prepare':prepare()
 elif a.step=='archive':archive(json.loads(STATE.read_text()))
 else:run(a.step)
