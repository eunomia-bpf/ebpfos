#!/usr/bin/env python3
"""Observe selected/control syscall progress during ordinary entry switches."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE=ROOT/'results/wk-sched-call-cost-20261017T175049Z';IMAGE=ROOT/'results/rt-cpu-arrivals-20261017-01/execution-image/bzImage';SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07'
STATE=ROOT/'.build/wk-whole-kernel/sched-switch-progress-current.json';ARMS=['active-forward','sham-forward','sham-reverse','active-reverse','observed-forward']
def packed(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v))
def command(raw,name,argv):
 q=subprocess.run(list(map(str,argv)),capture_output=True);packed(raw/(name+'.json.gz'),json.dumps(dict(argv=list(map(str,argv)),rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(q.stderr.decode(errors='replace')[-2500:])
def prepare():
 parent=BASE
 if not (parent/'replay-inputs.zip').is_file():
  if not STATE.exists():raise FileNotFoundError('retained derived-input replay required')
  parent=Path(json.loads(STATE.read_text())['raw'])
  if not (parent/'replay-inputs.zip').is_file():raise FileNotFoundError('retained derived-input replay required')
 name='wk-sched-switch-progress-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();STATE.write_text(json.dumps(dict(build=str(w),raw=str(r),phase='host preparation')))
 with zipfile.ZipFile(parent/'replay-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('build/source/')or n in ['build/component.o','build/fields.tsv','build/site.json','build/sample-plan.json','build/manager.o','build/observer.o']:
    p=w/n.removeprefix('build/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
 for name in ['controller.cpp','run.py']:
  p=w/'source'/HERE.relative_to(ROOT)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((HERE/name).read_bytes())
 sdk=SDK/'kernel-source';includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')];libraries=subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True).split()
 command(r,'build-controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include',w/'source'/HERE.relative_to(ROOT)/'controller.cpp',SDK/'tools/field_authority.o',SDK/'tools/field_authority_load.o',SDK/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',w/'controller'])
 identities=[]
 for role,p in [('execution-image',IMAGE),('native-BTF',IMAGE.with_name('vmlinux')),*[(n,w/n)for n in ['controller','component.o','fields.tsv','site.json','manager.o','observer.o']]]:identities.append(dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 with(HERE/'identities.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(identities[0]),lineterminator='\n');q.writeheader();q.writerows(identities)
 archive(w,r);STATE.write_text(json.dumps(dict(build=str(w),raw=str(r),phase='prepared; zero new guest verdicts')));print(STATE,flush=True)
def archive(w,r):
 with zipfile.ZipFile(r/'replay-inputs.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(w.rglob('*')):
   if p.is_file()and 'guest'not in p.parts and not any(x.endswith('-guest')for x in p.parts)and '__pycache__'not in p.parts:z.write(p,'build/'+str(p.relative_to(w)))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--arm',choices=ARMS);a=p.parse_args()
 if a.prepare:prepare();return
 if not a.arm:p.error('--prepare or --arm required')
 s=json.loads(STATE.read_text());w=Path(s['build']);r=Path(s['raw']);sys.path.insert(0,str(w/'source/tools'));sys.path.insert(0,str(w/'source/experiments/rt-live'));from component_run import guest
 files={n:w/n for n in ['controller','component.o','fields.tsv','site.json','manager.o','observer.o','sample-plan.json']};kind,order=a.arm.split('-');launch='/bin/busybox taskset -c 3 /controller '+kind+' '+order+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 guest(w/'guest',r,IMAGE,files,launch,a.arm,memory_mib=2048,timeout_seconds=300,retire_staging=True)
 rc=int(gzip.decompress((r/a.arm/'controller.rc.gz').read_bytes()));print(a.arm,'controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
