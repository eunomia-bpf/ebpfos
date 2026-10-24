#!/usr/bin/env python3
"""Compile original credential-output and process-query syscall entries."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--runtime-tools',type=Path,default=Path('/var/tmp/rt-directory-mutation-source-batches-20261022-01/compiler/result-tools'))
p.add_argument('--compiler-tools',type=Path,default=Path('/var/tmp/rt-inode-links-source-batches-20261022-01/compiler/read-once-compiler-tools'));a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
tools=a.runtime_tools.resolve();compiler=a.compiler_tools.resolve()
for phase,names in [('pipeline',['__x64_sys_getresuid','__x64_sys_getresgid','__x64_sys_getgroups','__x64_sys_getpgid','__x64_sys_getsid']),('callable-pipeline',['__x64_sys_getresuid', '__x64_sys_getresgid', '__x64_sys_getgroups', '__x64_sys_getpgid', '__x64_sys_getsid', '__x64_sys_getpid', '__x64_sys_getppid', '__x64_sys_gettid'])]:
 path=w/(phase+'-names.txt');path.write_text(''.join(v+'\n'for v in names));argv=base.copy()
 for flag,val in [('--functions-file',path),('--work',w/phase),('--out',r/phase),('--runtime-tools',tools),('--compiler-tools',compiler),('--jobs','1')]:argv[argv.index(flag)+1]=str(val)
 q=subprocess.run(argv,capture_output=True,text=True)
 (r/(phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(phase,q.returncode,q.stdout[-2500:],q.stderr[-2500:],flush=True);q.check_returncode()
 prepared=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()))
 print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in prepared]),flush=True)
 if phase=='callable-pipeline':(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()))
