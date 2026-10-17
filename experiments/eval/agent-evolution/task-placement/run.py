#!/usr/bin/env python3
"""Matched native/compiled placement costs through the existing task API."""
from pathlib import Path
import argparse,datetime,gzip,json,shlex,shutil,subprocess,sys,tarfile,zipfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest
SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07'
IMAGE=ROOT/'results/rt-task-views-20261017-01/execution-image/bzImage'
def packed(p,b):p.write_bytes(gzip.compress(b))
def prepare():
 name='wk-task-placement-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-placement-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 packed(r/'plan.json.gz',json.dumps(dict(question='Compare successful same-input mappings with native policy computation included inside timing',clock='CLOCK_MONOTONIC',boots=2,copies=3,policies=2,lengths=[12288,28672,2093056],trials_per_cell=31,cpus=4,memory_mib=2048,new_whole_image_credit=0,source_rebuild=False)).encode())
 z=zipfile.ZipFile(ROOT/'results/rt-placement-20261017-01/replay-inputs.zip')
 for name in z.namelist():
  if name.startswith(('experiments/rt-live/','tools/componentizer/idioms/'))and Path(name).suffix in ['.cpp','.h','.c']:
   p=w/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
 for name,target in [('.build/rt-whole-scheduler-20261016-01/compat/validated/policies-native.o','policies-native.o'),('.build/rt-whole-scheduler-20261016-01/compat/validated/task-manager.o','task-manager.o'),('.build/rt-whole-scheduler-20261016-01/compat/validated/fields.tsv','fields.tsv'),('results/rt-placement-20261017-01/validated/v0.o','v0.o'),('results/rt-placement-20261017-01/validated/v1.o','v1.o')]:
  (w/target).write_bytes(z.read(name))
 src=w/'source'/HERE.relative_to(ROOT)/'controller.cpp';src.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE/'controller.cpp',src)
 inc=['-I'+str(SDK/'kernel-source'/s)for s in ['include/uapi','tools/include','tools/lib']]
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 argv=['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',str(src),str(w/'policies-native.o'),str(SDK/'tools/field_authority.o'),str(SDK/'tools/field_authority_load.o'),str(SDK/'libbpf/libbpf.a'),*libs,'-lelf','-lz','-lzstd','-o',str(w/'controller')]
 p=subprocess.run(argv,capture_output=True,text=True);packed(r/'build.json.gz',json.dumps(dict(argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr)).encode());p.check_returncode()
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policies-native.o','task-manager.o','fields.tsv','v0.o','v1.o']:t.add(w/name,arcname=name)
 with tarfile.open(r/'controller-source.tar.gz','w:gz')as t:
  for p in sorted((w/'source').rglob('*')):
   if p.is_file():t.add(p,arcname=str(p.relative_to(w)))
 print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--label');p.add_argument('--reverse',action='store_true');a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state or not a.label:p.error('--state and --label required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o']};mode='reverse'if a.reverse else'forward'
 guest(w/'guest',r,IMAGE,files,f'/controller {mode} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if (r/a.label/'summary.json.gz').exists():print(gzip.decompress((r/a.label/'summary.json.gz').read_bytes()).decode(),flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
