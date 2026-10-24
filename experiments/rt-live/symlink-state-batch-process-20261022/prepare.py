#!/usr/bin/env python3
"""Compile small filesystem callbacks from configured Linux C."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tools',type=Path,default=Path('/var/tmp/rt-group-query-changing-credentials-20261022-01/repair'));a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
phase='pipeline';names=w/'names.txt';names.write_text('simple_get_link\nnoop_fsync\nsimple_statfs\ndcache_dir_close\n');image=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image');tools=a.tools.resolve()
for flag,val in [('--functions-file',names),('--work',w/phase),('--out',r/phase),('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage')]:base[base.index(flag)+1]=str(val)
q=subprocess.run(base,capture_output=True,text=True);(r/(phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-2200:],q.stderr[-1500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()));(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=v.get('reason'))for v in prepared]),flush=True)

# Rejection in a later publication context stays negative; add a fresh usable root.
phase='closed';names.write_text('generic_read_dir\n')
for flag,val in [('--work',w/phase),('--out',r/phase)]:base[base.index(flag)+1]=str(val)
q=subprocess.run(base,capture_output=True,text=True);(r/(phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-1000:],q.stderr[-600:],flush=True);q.check_returncode()
prepared+=json.loads(gzip.decompress((r/phase/'prepared.json.gz').read_bytes()));(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(prepared).encode()))

controller=json.loads(gzip.decompress(Path('results/rt-directory-position-state-batch-process-20261022-01/controller-build-command.json.gz').read_bytes()))['argv'];controller[controller.index('-o')+1]=str(w/'controller');q=subprocess.run(controller,capture_output=True,text=True);(r/'controller-rebuild-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=controller,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print('controller',q.returncode,q.stderr[-900:],flush=True);q.check_returncode()
