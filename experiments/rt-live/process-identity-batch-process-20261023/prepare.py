#!/usr/bin/env python3
"""Record refused process identity offers, then admit real/effective GID queries."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tools',type=Path,default=Path('/var/tmp/rt-group-query-changing-credentials-20261022-01/repair'));p.add_argument('--phase',choices=['refused-source','pipeline'],default='pipeline');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
phase=a.phase;names=w/(phase+'-names.txt');names.write_text('__x64_sys_getpid\n__x64_sys_getppid\n'if phase=='refused-source'else'__x64_sys_getgid\n__x64_sys_getegid\n');image=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image');tools=a.tools.resolve()
for flag,val in [('--functions-file',names),('--work',w/phase),('--out',r/phase),('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage')]:base[base.index(flag)+1]=str(val)
q=subprocess.run(base,capture_output=True,text=True);(r/(phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-2200:],q.stderr[-1500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()));(r/('refused-process-identity-functions.json.gz'if phase=='refused-source'else'functions.json.gz')).write_bytes(gzip.compress(json.dumps(prepared).encode()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=v.get('reason'))for v in prepared]),flush=True)

summary=json.loads(gzip.decompress((r/phase/'summary.json.gz').read_bytes()));expected=dict(selected=2,compiled=1,admitted=0)if phase=='refused-source'else dict(selected=2,compiled=2,admitted=2);assert summary==expected
assert all(v['status']==('native'if phase=='refused-source'else'emitted')for v in prepared)

controller=json.loads(gzip.decompress(Path('results/rt-directory-position-state-batch-process-20261022-01/controller-build-command.json.gz').read_bytes()))['argv'];controller[controller.index('-o')+1]=str(w/'controller');q=subprocess.run(controller,capture_output=True,text=True);(r/'controller-rebuild-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=controller,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print('controller',q.returncode,q.stderr[-900:],flush=True);q.check_returncode()
