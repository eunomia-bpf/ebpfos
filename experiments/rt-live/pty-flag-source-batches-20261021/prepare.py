#!/usr/bin/env python3
"""Compile terminal/file entries with explicit RCU scopes for scalar access through the scoped source entry point."""
import argparse,gzip,json,subprocess,shlex
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--only-state',action='store_true');a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
tools=w/'runtime-tools';tools.mkdir(exist_ok=True)
frozen=Path('.build/rt-credential-batches-20261020-01/query-tools').resolve()
for tool in frozen.iterdir():
 if tool.name not in ['kop-bindings.so','driver','component-driver-current']:(tools/tool.name).symlink_to(tool.resolve())
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','analysis','passes','mc','mcparser','x86','transformutils'],text=True))
build=['clang++-18','-O2',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include','-shared','-fPIC','-Wl,-z,defs','tools/componentizer/idioms/koperation_bindings.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',str(tools/'kop-bindings.so')]
q=subprocess.run(build,capture_output=True,text=True)
(r/'instruction-pass-build-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
scope_flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','linker','passes','analysis'],text=True))
for label,source in [('query-scope-test','tools/componentizer/component_link/test_native_query_scopes.cpp'),('writer-driver','tools/componentizer/whole_kernel/batch_driver.cpp')]:
 argv=['clang++-18','-O2',*scope_flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include',source,'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',str(tools/label)]
 q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-build-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
 if label=='query-scope-test':
  q=subprocess.run([str(tools/label)],capture_output=True,text=True);(r/'query-scope-test-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=[str(tools/label)],rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
(tools/'driver').symlink_to(tools/'writer-driver')
(tools/'component-driver-current').symlink_to(tools/'writer-driver')
template=json.loads(gzip.decompress(Path('results/rt-priority-abi-batches-20261020-01/pipeline-command.json.gz').read_bytes()))['argv']
groups=[('pipeline',['pty_get_lock','pty_get_pktmode','pty_set_lock','pty_set_pktmode']),('state-pipeline',['hung_up_tty_compat_ioctl','tty_hung_up_p','vfs_setpos','generic_check_addressable'])]
for phase,names in groups:
 if a.only_state and phase=='pipeline':continue
 names_file=w/(phase+'-names.txt');names_file.write_text(''.join(v+'\n'for v in names));argv=template.copy()
 for flag,value in [('--functions-file',names_file),('--work',w/phase),('--out',r/phase),('--jobs','1'),('--runtime-tools',tools)]:argv[argv.index(flag)+1]=str(value)
 q=subprocess.run(argv,capture_output=True,text=True)
 (r/(phase+'-prepare-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(phase,q.stdout[-1800:],q.stderr[-1000:],flush=True);q.check_returncode()
prepared=[]
for phase,names in groups:prepared+=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()))
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()))
print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in prepared]))
