#!/usr/bin/env python3
"""Build and run the scoped, real-syscall per-process version demonstration."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
from component_run import guest
from task_views_report import NAMES,report
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['manifest','image','native-image','work','out','csv','sdk','libbpf','authority','authority-load']:
  p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def build(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-1600:])
 rows=json.loads(gzip.decompress(a.manifest.read_bytes()));files={};selected=[]
 for f,name in enumerate(NAMES):
  row=next(r for r in rows if r['function']==name and r['status']=='emitted');selected.append(row)
  bc=Path(row['object']).with_name('component-final.bc');table=w/f'f{f}.fields';table.write_bytes(Path(row['fields']).read_bytes());files[table.name]=table
  for v,opt in enumerate(['-O0','-O2']):
   obj=w/f'v{v}-f{f}.o';build(f'emit-v{v}-f{f}',['llc-18','-mtriple=bpf','-mcpu=v4',opt,'-filetype=obj',bc,'-o',obj]);files[obj.name]=obj
 (out/'selected-inputs.json.gz').write_bytes(gzip.compress(json.dumps(selected).encode()))
 includes=['-I'+str(a.sdk.resolve()/x)for x in ['include/uapi','tools/include','tools/lib']]
 for source,name in [('task_views','task-manager.o'),('task_views_observe','observer.o')]:
  build(source,['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,'-I/usr/include/x86_64-linux-gnu','-c',HERE/(source+'.bpf.c'),'-o',w/name]);files[name]=w/name
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 build('controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=3','-DRT_INDEPENDENT_OBJECTS',*includes,'-I/usr/lib/llvm-18/include',HERE/'task_views_demo.cpp',a.authority.resolve(),a.authority_load.resolve(),a.libbpf.resolve(),*libs,'-lelf','-lz','-lzstd','-o',w/'demo']);files['demo']=w/'demo'
 # Separate serial boots keep the native Linux oracle independent and avoid
 # guest-to-guest CPU contention in these small automatic cost samples.
 for label in ['original-cost','native-cost','compiled-cost','native-observed','compiled-observed']:
  arm,scope=label.split('-');image=a.native_image if arm=='original'else a.image
  launch=f'/demo {arm} {scope} > /output/demo.log 2>&1\necho $? > /output/demo.rc\n'
  guest(w/'runtime',out/'kvm',image.resolve(),files,launch,label,retire_staging=True,timeout_seconds=180)
 report(out/'kvm',a.csv.resolve())

if __name__=='__main__':main()
