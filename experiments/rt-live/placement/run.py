#!/usr/bin/env python3
"""Compose checked scalar placement policies; exercise real per-task mmap entries."""
import argparse,gzip,json,shlex,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;RT=HERE.parent;ROOT=RT.parents[1]
sys.path.insert(0,str(RT))
from component_run import guest
from report import report

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['manifest','image','native-image','sdk','work','out','csv']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 sdk=a.sdk.resolve()
 def build(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2000:])
 row=next(r for r in json.loads(gzip.decompress(a.manifest.read_bytes()))if r['function']=='__x64_sys_mmap'and r['status']=='emitted')
 base=Path(row['object']).with_name('component-final.bc');(out/'selected.json.gz').write_bytes(gzip.compress(json.dumps(row).encode()))
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 tool=w/'call-argument-policy'
 build('compiler',['clang++-18','-O1',*flags,'-std=c++17',ROOT/'tools/componentizer/component_link/call_argument_policy.cpp','-o',tool])
 build('policy-source',['clang-18','-target','bpf','-O0','-Xclang','-disable-O0-optnone','-emit-llvm','-c',HERE/'policies.c','-o',w/'policies-stack.bc'])
 build('policy-ssa',['opt-18','-passes=mem2reg',w/'policies-stack.bc','-o',w/'policies.bc'])
 for v,name in enumerate(['compact','segregated']):
  build(name+'-extract',['llvm-extract-18','--func='+name,w/'policies.bc','-o',w/(name+'.bc')])
  build(name+'-compose',[tool,base,w/(name+'.bc'),'__x64_sys_mmap','__ebpfos_native_packet_ksys_mmap_pgoff','0',out/f'v{v}.bc',out/f'v{v}.obligations.json',name])
  build(name+'-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',out/f'v{v}.bc','-o',out/f'v{v}.o'])
 table=w/'fields.tsv';table.write_bytes(Path(row['fields']).read_bytes())
 inc=['-I'+str(sdk/'kernel-source'/s)for s in ['include/uapi','tools/include','tools/lib']]
 build('native-policy',['clang-18','-O2','-c',HERE/'policies.c','-o',w/'policies-native.o'])
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 build('controller',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',HERE/'demo.cpp',w/'policies-native.o',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/'demo'])
 files={'demo':w/'demo','fields.tsv':table}
 for source,target in [('task_views','task-manager.o'),('task_views_observe','observer.o')]:
  build(source,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*inc,'-I/usr/include/x86_64-linux-gnu','-c',RT/(source+'.bpf.c'),'-o',w/target]);files[target]=w/target
 for v in range(2):files[f'v{v}.o']=out/f'v{v}.o'
 for label in ['native-cost','compiled-cost','compiled-observed']:
  mode,scope=label.split('-');image=a.native_image if mode=='native'else a.image
  launch=f'/demo {mode} {scope} > /output/demo.log 2>&1\necho $? > /output/demo.rc\n'
  guest(w/'runtime',out/'kvm',image.resolve(),files,launch,label,retire_staging=True,timeout_seconds=180)
 report(out/'kvm',a.csv.resolve())
if __name__=='__main__':main()
