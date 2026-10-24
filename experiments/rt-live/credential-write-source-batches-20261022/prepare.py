#!/usr/bin/env python3
"""Compile original credential output syscalls with the existing checked user-write boundary."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--image-root',type=Path);p.add_argument('--phase')
p.add_argument('--runtime-tools',type=Path,default=Path('/var/tmp/rt-directory-cookie-source-batches-20261022-01/repair/runtime-tools'))
p.add_argument('--compiler-tools',type=Path,default=Path('/var/tmp/rt-directory-cookie-source-batches-20261022-01/repair/compiler-tools'));a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
tools=a.runtime_tools.resolve();compiler=a.compiler_tools.resolve()
registry=Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()
lines=registry.read_text().splitlines();first=lines.index('NATIVE_FUNCTION(ebpfos_native_put_user_4, ebpfos_native_put_user_4, KF_SLEEPABLE)')
assert lines[first+1]=='NATIVE_ARG(ebpfos_native_put_user_4, 1, "arg:address")'and lines[first+2]=='NATIVE_POINTEE_TAG(ebpfos_native_put_user_4, 1, "user")'
selected=w/'user-write.def';selected.write_text('\n'.join(lines[first:first+3])+'\n')
(r/'selected-user-write.def.gz').write_bytes(gzip.compress(selected.read_bytes()))
names=['__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups']
phase='pipeline'
if a.image_root:
 phase='registered-pipeline';names+=['__x64_sys_umask','__x64_sys_personality','__x64_sys_getuid','__x64_sys_geteuid']
if a.phase:phase=a.phase
for phase,names in [(phase,names)]:
 path=w/(phase+'-names.txt');path.write_text(''.join(v+'\n'for v in names));argv=base.copy()
 for flag,val in [('--functions-file',path),('--work',w/phase),('--out',r/phase),('--runtime-tools',tools),('--compiler-tools',compiler),('--jobs','1'),('--native-set',selected),('--native-registry',registry)]:argv[argv.index(flag)+1]=str(val)
 if a.image_root:
  for flag,val in [('--btf',a.image_root.resolve()/'vmlinux'),('--image',a.image_root.resolve()/'arch/x86/boot/bzImage')]:argv[argv.index(flag)+1]=str(val)
 q=subprocess.run(argv,capture_output=True,text=True)
 (r/(phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(phase,q.returncode,q.stdout[-2500:],q.stderr[-2500:],flush=True);q.check_returncode()
 prepared=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()))
 print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in prepared]),flush=True)
 (r/(phase+'-functions.json.gz')).write_bytes(gzip.compress(json.dumps(prepared).encode()))
 (r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()))
