#!/usr/bin/env python3
"""Request one finite original-C provider wave for the PID-query refusals."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tools',type=Path,default=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair'));a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
names=w/'names.txt';names.write_text('__x64_sys_getpid\n__x64_sys_getppid\n__x64_sys_gettid\n__x64_sys_getuid\n__x64_sys_geteuid\n__x64_sys_getgid\n__x64_sys_getegid\n__x64_sys_getgroups\n__x64_sys_getresuid\n__x64_sys_getresgid\n');image=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image');tools=a.tools.resolve()
for flag,val in [('--functions-file',names),('--work',w/'pipeline'),('--out',r/'pipeline'),('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage')]:base[base.index(flag)+1]=str(val)
base.extend(['--provider-refusals',str(Path('results/rt-identity-query-source-batches-20261022-01/pipeline/verified.json.gz').resolve())])
q=subprocess.run(base,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-2200:],q.stderr[-1500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/'pipeline/prepared.json.gz').read_bytes()));(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=v.get('reason'))for v in prepared]),flush=True)

selection=json.loads(gzip.decompress((r/'pipeline/source-selection.json.gz').read_bytes()));helper=next(v for v in selection if v['function']=='__task_pid_nr_ns')
argv=['llvm-dis-18',helper['source_provider'],'-o','-'];q=subprocess.run(argv,capture_output=True,text=True);q.check_returncode()
assembly=[v.strip()for v in q.stdout.splitlines()if 'asm 'in v and ('call'in v.lower()or'preempt'in v.lower())]
(r/'PID-provider-assembly-calls.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,assembly_calls=assembly,stderr=q.stderr)).encode()))
