#!/usr/bin/env python3
"""Compile original inode-accounting members and file-position entries."""
import argparse,gzip,json,subprocess,shlex
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--component-driver',type=Path,default=Path('/var/tmp/rt-pty-flag-source-batches-20261021-01/scope-tools/writer-driver'));a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
names=['__inode_add_bytes','__inode_sub_bytes','generic_file_llseek_size','fixed_size_llseek','no_seek_end_llseek'];(w/'names.txt').write_text(''.join(v+'\n'for v in names))
tools=w/'runtime-tools';tools.mkdir(exist_ok=True)
frozen=Path('.build/rt-credential-batches-20261020-01/query-tools').resolve()
for tool in frozen.iterdir():
 if tool.name not in ['kop-bindings.so','component-driver-current']:(tools/tool.name).symlink_to(tool.resolve())
(tools/'component-driver-current').symlink_to(a.component_driver.resolve(strict=True))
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
# The bounded closure needs the current extractor; keep all other compiler tools shared.
compiler=w/'compiler-tools';compiler.mkdir(exist_ok=True)
for tool in Path('.build/u-overhead-syscall-more-20261019/compiler').iterdir():
 if tool.name!='units':(compiler/tool.name).symlink_to(tool.resolve())
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','linker','passes','analysis'],text=True))
build=['clang++-18','-O2',*flags,'-std=c++17','tools/componentizer/whole_kernel/batch_units.cpp','-o',str(compiler/'units'),'-Ikernel/tools/lib','-Ikernel/tools/include','-l:libbpf.so.1','-lelf','-lz','-lzstd']
q=subprocess.run(build,capture_output=True,text=True);(r/'units-build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
(w/'closure-names.txt').write_text(''.join(v+'\n'for v in names+['file_seek_cur_needs_f_lock']))
for flag,path in [('--functions-file',w/'closure-names.txt'),('--compiler-tools',compiler),('--work',w/'current-closure-pipeline'),('--out',r/'current-closure-pipeline')]:argv[argv.index(flag)+1]=str(path)
argv+=['--component-closure'];q=subprocess.run(argv,capture_output=True,text=True)
(r/'current-closure-prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2500:],q.stderr[-1500:],flush=True);q.check_returncode()
closed=json.loads(gzip.decompress((r/'current-closure-pipeline/prepared.json.gz').read_bytes()));combined={v['function']:v for v in prepared}
for v in closed:
 if v['function']not in combined or v['status']=='emitted'or combined[v['function']]['status']!='emitted':combined[v['function']]=v
(r/'functions-before-closure.json.gz').write_bytes(raw)
combined=list(combined.values())
for index,v in enumerate(combined,1):v['id']=index
raw=gzip.compress(json.dumps(combined).encode());(r/'functions.json.gz').write_bytes(raw);(r/'current-functions.json.gz').write_bytes(raw)

# Read only the selected native callers to explain counter coverage.
readback=['llvm-objdump-18','-d','--disassemble-symbols=generic_file_llseek_size,shmem_file_llseek,file_seek_cur_needs_f_lock',argv[argv.index('--btf')+1]]
q=subprocess.run(readback,capture_output=True,text=True);(r/'native-seek-callers-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=readback,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
