#!/usr/bin/env python3
"""Build storage binding and retain exact compiler/control diagnostics."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--controls-only',action='store_true');a=p.parse_args();w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
def run(name,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(name+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(name,q.returncode,q.stdout[-600:],q.stderr[-1600:],flush=True);q.check_returncode();return q.stdout
cxx=shlex.split(run('llvm-flags',['llvm-config-18','--cxxflags']))
ld=shlex.split(run('llvm-link',['llvm-config-18','--ldflags','--libs','core','irreader','bitwriter','passes','support','--system-libs']))
common=['clang++-18',*cxx,'-std=c++20','-O2','-g','-I','kernel/tools/lib','-I','kernel/tools/include']
lib=['-l:libbpf.so.1','-lelf','-lz','-lzstd']
for source,target,flags in [('kernel_global_storage_pass.cpp','kernel-globals.so',['-fPIC','-shared']),('typed_kernel_globals.cpp','typed-globals',[]),('prepare_global_vars.cpp','storage-views',[])]:
 if not a.controls_only:run('build-'+target,[*common,*flags,'tools/componentizer/native_set/'+source,'-o',w/target,*ld,*lib])
run('storage-controls',['python3','tools/componentizer/native_set/test_typed_kernel_globals.py','--tool',w/'typed-globals','--encoder',w/'storage-views','--pahole','/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole','--plugin',w/'kernel-globals.so','--out',w/'storage-controls'])
run('equality-controls',['python3','tools/componentizer/native_set/test_equality_kernel_globals.py','--tool',w/'typed-globals','--encoder',w/'storage-views','--pahole','/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole','--out',w/'equality-controls'])
