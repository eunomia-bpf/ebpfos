#!/usr/bin/env python3
"""Verify a finite original-C batch of resource limits, accounting and credential queries."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tools',type=Path,default=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair'));a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
names=w/'names.txt';names.write_text('__x64_sys_getrlimit\n__x64_sys_prlimit64\n__x64_sys_times\n__x64_sys_sched_get_priority_max\n__x64_sys_sched_get_priority_min\n__x64_sys_getuid\n__x64_sys_geteuid\n__x64_sys_getgid\n__x64_sys_getegid\n__x64_sys_getgroups\n__x64_sys_getresuid\n__x64_sys_getresgid\n');image=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image');tools=a.tools.resolve()
for flag,val in [('--functions-file',names),('--work',w/'pipeline'),('--out',r/'pipeline'),('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage')]:base[base.index(flag)+1]=str(val)
q=subprocess.run(base,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-2200:],q.stderr[-1500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/'pipeline/prepared.json.gz').read_bytes()));(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=v.get('reason'))for v in prepared]),flush=True)
progress=json.loads(gzip.decompress((r/'pipeline/compile-progress.json.gz').read_bytes()));assembly=[]
for item in progress:
 if item['function']not in {'__x64_sys_getrlimit','__x64_sys_prlimit64'}:continue
 argv=['llvm-dis-18',item['source_provider'],'-o','-'];q=subprocess.run(argv,capture_output=True,text=True);q.check_returncode()
 assembly.append(dict(function=item['function'],argv=argv,rc=q.returncode,assembly_calls=[line.strip()for line in q.stdout.splitlines()if 'asm 'in line and ('call'in line.lower()or'preempt'in line.lower())],stderr=q.stderr))
(r/'resource-assembly-calls.json.gz').write_bytes(gzip.compress(json.dumps(assembly).encode()))
# Import one finite wave of the original C dependencies named by loading failures.
(r/'initial-functions.json.gz').write_bytes((r/'functions.json.gz').read_bytes())
provider=list(base)
for flag,val in [('--work',w/'provider-pipeline'),('--out',r/'provider-pipeline')]:provider[provider.index(flag)+1]=str(val)
provider.extend(['--provider-refusals',str(r/'pipeline/verified.json.gz')])
q=subprocess.run(provider,capture_output=True,text=True);(r/'provider-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=provider,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print('provider',q.returncode,q.stdout[-2200:],q.stderr[-1500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/'provider-pipeline/prepared.json.gz').read_bytes()));(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=v.get('reason'))for v in prepared]),flush=True)
