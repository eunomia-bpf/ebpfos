#!/usr/bin/env python3
"""Exercise existing admitted per-task mmap versions over one actual mm."""
import argparse,gzip,json,shlex,subprocess,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;RT=HERE.parent;ROOT=RT.parents[1]
sys.path.insert(0,str(RT))
from component_run import guest
from shared_mm_report import report

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['image','native-image','sdk','work','out','csv']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--arms',nargs='+',default=['native-cost','compiled-cost','compiled-observed'])
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def build(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2500:])
 archive=ROOT/'results/rt-placement-20261017-01/replay-inputs.zip'
 with zipfile.ZipFile(archive)as z:
  for n in ['fields.tsv','v2.o','v3.o']:
   source='.build/rt-whole-scheduler-20261016-01/compat/validated/fields.tsv'if n=='fields.tsv'else 'results/rt-placement-20261017-01/validated/v'+str(int(n[1])-2)+'.o'
   (w/n).write_bytes(z.read(source))
 with zipfile.ZipFile(ROOT/'results/rt-task-views-20261017-01/replay-inputs.zip')as z:
  for v in range(2):(w/f'v{v}.o').write_bytes(z.read(f'guest-inputs/v{v}-f2.o'))
 sdk=a.sdk.resolve();inc=['-I'+str(sdk/'kernel-source'/s)for s in ['include/uapi','tools/include','tools/lib']]
 build('policy-source',['clang-18','-O2','-c',RT/'placement/policies.c','-o',w/'policies.o'])
 build('stimulus',['clang-18','-O2','-fno-stack-protector','-fno-builtin','-c',HERE/'worker.c','-o',w/'worker.o'])
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 build('controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',HERE/'demo.cpp',w/'worker.o',w/'policies.o',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/'demo'])
 files={n:w/n for n in ['fields.tsv','v0.o','v1.o','v2.o','v3.o','demo']}
 for source,target in [('task_views','task-manager.o'),('task_views_observe','observer.o')]:
  build(source,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*inc,'-I/usr/include/x86_64-linux-gnu','-c',RT/(source+'.bpf.c'),'-o',w/target]);files[target]=w/target
 for label in a.arms:
  mode,scope=label.split('-');image=a.native_image if mode=='native'else a.image
  launch=f'/demo {mode} {scope} > /output/demo.log 2>&1\necho $? > /output/demo.rc\n'
  guest(w/'runtime',out/'kvm',image.resolve(),files,launch,label,retire_staging=True,timeout_seconds=180)
 if set(a.arms)=={'native-cost','compiled-cost','compiled-observed'}:print(json.dumps(report(out/'kvm',a.csv.resolve())))
if __name__=='__main__':main()
