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
 p.add_argument('--policy-source',type=Path,default=RT/'placement/policies.c',help='Recompose both checked hint policies from this source instead of reusing archived objects')
 p.add_argument('--demo-source',type=Path,default=HERE/'demo.cpp')
 p.add_argument('--worker-source',type=Path,default=HERE/'worker.c')
 p.add_argument('--exec-worker-source',type=Path,help='Freestanding native stimulus for exec lease checks')
 p.add_argument('--component-manifest',type=Path,help='Additional verified exports for controllers that read task-components.json')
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
 if a.policy_source:
  with zipfile.ZipFile(archive)as z:
   (w/'original.bc').write_bytes(z.read('results/rt-catalog8459-20261016-01/artifacts/__x64_sys_mmap/component-final.bc'))
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
  tool=w/'call-argument-policy'
  build('policy-compiler',['clang++-18','-O1',*flags,'-std=c++17',ROOT/'tools/componentizer/component_link/call_argument_policy.cpp','-o',tool])
  build('policy-ir',['clang-18','-target','bpf','-O0','-Xclang','-disable-O0-optnone','-emit-llvm','-c',a.policy_source,'-o',w/'policies-stack.bc'])
  build('policy-ssa',['opt-18','-passes=mem2reg',w/'policies-stack.bc','-o',w/'policies.bc'])
  for v,name in enumerate(['compact','segregated'],2):
   build(name+'-extract',['llvm-extract-18','--func='+name,w/'policies.bc','-o',w/(name+'.bc')])
   build(name+'-compose',[tool,w/'original.bc',w/(name+'.bc'),'__x64_sys_mmap','__ebpfos_native_packet_ksys_mmap_pgoff','0',w/f'v{v}.bc',w/f'v{v}.obligations.json',name])
   build(name+'-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',w/f'v{v}.bc','-o',w/f'v{v}.o'])
 sdk=a.sdk.resolve();inc=['-I'+str(sdk/'kernel-source'/s)for s in ['include/uapi','tools/include','tools/lib']]
 build('policy-source',['clang-18','-O2','-c',a.policy_source or RT/'placement/policies.c','-o',w/'policies.o'])
 build('stimulus',['clang-18','-O2','-fno-stack-protector','-fno-builtin','-c',a.worker_source,'-o',w/'worker.o'])
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 build('controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',a.demo_source,w/'worker.o',w/'policies.o',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/'demo'])
 files={n:w/n for n in ['fields.tsv','v0.o','v1.o','v2.o','v3.o','demo']}
 if a.exec_worker_source:
  build('exec-stimulus',['clang-18','-static','-nostdlib','-O2','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-pie','-no-pie','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',a.exec_worker_source,w/'policies.o','-o',w/'exec-worker'])
  files['exec-worker']=w/'exec-worker'
 versions=[[dict(function='__x64_sys_mmap',object=f'/v{v}.o',fields='/fields.tsv')]for v in range(4)]
 if a.component_manifest:
  additional=json.loads(gzip.decompress(a.component_manifest.read_bytes()))
  for f,row in enumerate(additional,1):
   name=row['function'];bc=Path(row['object']).with_name('component-final.bc');table=w/f'f{f}.fields';table.write_bytes(Path(row['fields']).read_bytes());files[table.name]=table
   for v in range(4):
    obj=w/f'v{v}-f{f}.o';build(f'emit-v{v}-f{f}',['llc-18','-mtriple=bpf','-mcpu=v4','-O0'if v%2==0 else'-O2','-filetype=obj',bc,'-o',obj]);files[obj.name]=obj
    versions[v].append(dict(function=name,object='/'+obj.name,fields='/'+table.name))
  (out/'additional-inputs.json.gz').write_bytes(gzip.compress(json.dumps(additional).encode()))
 component=w/'task-components.json';component.write_text(json.dumps(versions));files[component.name]=component
 for source,target in [('task_views','task-manager.o'),('task_views_observe','observer.o')]:
  build(source,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*inc,'-I/usr/include/x86_64-linux-gnu','-c',RT/(source+'.bpf.c'),'-o',w/target]);files[target]=w/target
 for label in a.arms:
  mode,scope=label.split('-',1);image=a.native_image if mode=='native'else a.image
  launch=f'/demo {mode} {scope} > /output/demo.log 2>&1\necho $? > /output/demo.rc\n'
  guest(w/'runtime',out/'kvm',image.resolve(),files,launch,label,retire_staging=True,timeout_seconds=180)
 if set(a.arms)=={'native-cost','compiled-cost','compiled-observed'}:print(json.dumps(report(out/'kvm',a.csv.resolve())))
 if set(a.arms)=={'native-functional','compiled-functional','compiled-observed-functional'}:print(json.dumps(report(out/'kvm',a.csv.resolve(),functional=True)))
if __name__=='__main__':main()
