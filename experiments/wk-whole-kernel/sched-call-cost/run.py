#!/usr/bin/env python3
"""Matched sched_yield syscall spans on two unchanged resident compiled copies."""
from pathlib import Path
import argparse,datetime,gzip,hashlib,importlib.util,json,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
ARMS=['active-forward','sham-forward','sham-reverse','active-reverse','observed-forward']
IMAGE=ROOT/'results/rt-cpu-arrivals-20261017-01/execution-image/bzImage'
SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07'
SOURCE=ROOT/'results/rt-image-intake-20261017-01/batch-25/artifacts/do_sched_yield'
def packed(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def command(raw,label,argv):
 p=subprocess.run(list(map(str,argv)),capture_output=True);packed(raw/(label+'.json.gz'),json.dumps(dict(argv=list(map(str,argv)),rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-2500:])
def prepare():
 state=ROOT/'.build/wk-whole-kernel/sched-call-cost-current.json'
 if state.exists() and json.loads(state.read_text())['phase']=='host preparation':
  saved=json.loads(state.read_text());w=Path(saved['build']);r=Path(saved['raw'])
 else:
  name='wk-sched-call-cost-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir()
  state.write_text(json.dumps(dict(build=str(w),raw=str(r),phase='host preparation')))
 # Freeze just the complete controller include/launch closure, not image/IR/BTF.
 sources=[HERE/'controller.cpp',HERE/'run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c',ROOT/'experiments/rt-live/component_run.py',ROOT/'experiments/rt-live/entry_build.py',ROOT/'experiments/rt-live/ondemand_switch.cpp',ROOT/'experiments/rt-live/function_entries.bpf.c',ROOT/'experiments/rt-live/entry_counts.bpf.c',ROOT/'tools/componentizer/idioms/field_authority.h',*sorted((ROOT/'archive/experiments/rt-live').glob('*.h'))]
 for p in sources:
  dest=w/'source'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
 runtime=w/'source/experiments/rt-live'
 # entry_build's unchanged build command compiles the scoped includer.
 libraries=subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True).split()
 sdk=SDK/'kernel-source';includes=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
 for src,out,defines in [('function_entries.bpf.c','manager.o',['-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS']),('entry_counts.bpf.c','observer.o',['-DRT_ENTRY_CAPACITY=16'])]:
  command(r,'build-'+out,['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*defines,*includes,'-I/usr/include/x86_64-linux-gnu','-c',runtime/src,'-o',w/out])
 command(r,'build-controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include',w/'source'/HERE.relative_to(ROOT)/'controller.cpp',SDK/'tools/field_authority.o',SDK/'tools/field_authority_load.o',SDK/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',w/'controller'])
 for src,dest in [('component.o','component.o'),('fields.tsv','fields.tsv'),('entry-sites.json','site.json')]:shutil.copyfile(SOURCE/src,w/dest)
 (w/'sample-plan.json').write_text(json.dumps([dict(function='do_sched_yield',slot=0,result_bits=0,scalar_differential=False)]))
 identities=[]
 for role,p in [('image',IMAGE),('native-BTF',IMAGE.with_name('vmlinux')),('source-final',SOURCE/'component-final.bc'),*[(n,w/n)for n in ['controller','manager.o','observer.o','component.o','fields.tsv','site.json']]]:
  identities.append(dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 packed(r/'identities.json.gz',json.dumps(identities).encode())
 with zipfile.ZipFile(r/'replay-inputs.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for p in sorted(w.rglob('*')):
   if p.is_file():z.write(p,'build/'+str(p.relative_to(w)))
 state.write_text(json.dumps(dict(build=str(w),raw=str(r),phase='prepared; zero guest verdicts')));print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--arm',choices=ARMS);a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state or not a.arm:p.error('--state and --arm required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);sys.path.insert(0,str(w/'source/tools'));sys.path.insert(0,str(w/'source/experiments/rt-live'));from component_run import guest
 files={n:w/n for n in ['controller','manager.o','observer.o','component.o','fields.tsv','site.json','sample-plan.json']};kind,order=a.arm.split('-')
 launch='/bin/busybox taskset -c 0 /controller '+kind+' '+order+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 guest(w/'guest',r,IMAGE,files,launch,a.arm,memory_mib=2048,timeout_seconds=300,retire_staging=True)
 rc=int(gzip.decompress((r/a.arm/'controller.rc.gz').read_bytes()));print(json.dumps(dict(arm=a.arm,controller_rc=rc)),flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
