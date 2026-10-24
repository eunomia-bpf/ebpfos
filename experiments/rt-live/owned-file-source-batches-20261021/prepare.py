#!/usr/bin/env python3
"""Compile three original file-state callbacks through the scoped source entry point."""
import argparse,gzip,json,subprocess,shlex
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
names=['simple_open','generic_file_open','null_lseek'];(w/'names.txt').write_text(''.join(v+'\n'for v in names))
tools=w/'runtime-tools';tools.mkdir(exist_ok=True)
frozen=Path('.build/rt-credential-batches-20261020-01/query-tools').resolve()
for tool in frozen.iterdir():
 if tool.name!='kop-bindings.so':(tools/tool.name).symlink_to(tool.resolve())
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','analysis','passes','mc','mcparser','x86','transformutils'],text=True))
build=['clang++-18','-O2',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include','-shared','-fPIC','-Wl,-z,defs','tools/componentizer/idioms/koperation_bindings.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',str(tools/'kop-bindings.so')]
q=subprocess.run(build,capture_output=True,text=True)
(r/'instruction-pass-build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
argv=json.loads(gzip.decompress(Path('results/rt-priority-abi-batches-20261020-01/pipeline-command.json.gz').read_bytes()))['argv']
for flag,value in [('--functions-file',w/'names.txt'),('--work',w/'pipeline'),('--out',r/'pipeline'),('--jobs','1'),('--runtime-tools',tools)]:argv[argv.index(flag)+1]=str(value)
q=subprocess.run(argv,capture_output=True,text=True)
(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
print(q.stdout[-2500:],q.stderr[-3500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/'pipeline/prepared.json.gz').read_bytes()))
raw=gzip.compress(json.dumps(prepared).encode());(r/'functions.json.gz').write_bytes(raw);(r/'current-functions.json.gz').write_bytes(raw)
print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in prepared]))
