#!/usr/bin/env python3
"""Rebuild mmap and munmap from current configured Linux source."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--phase',default='mapping-source-pipeline');p.add_argument('--image-root',type=Path,default=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image'));p.add_argument('--tools',type=Path,default=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair'));a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=json.loads(gzip.decompress(Path('results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
selected=w/'user-write.def';selected.write_bytes(gzip.decompress(Path('results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
names=['__x64_sys_mmap','__x64_sys_munmap'];path=w/'matched-names.txt';path.write_text(''.join(v+'\n'for v in names));image=a.image_root.resolve();tools=a.tools.resolve()
for flag,val in [('--functions-file',path),('--work',w/a.phase),('--out',r/a.phase),('--runtime-tools',tools/'runtime-tools'),('--compiler-tools',tools/'compiler-tools'),('--jobs','1'),('--native-set',selected),('--native-registry',Path('.build/rt-credential-framework-image-20261020-01/source/include/linux/ebpfos_native_set.def').resolve()),('--btf',image/'vmlinux'),('--image',image/'arch/x86/boot/bzImage')]:base[base.index(flag)+1]=str(val)
q=subprocess.run(base,capture_output=True,text=True);(r/(a.phase+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=base,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-2000:],q.stderr[-1500:],flush=True);q.check_returncode()
prepared=json.loads(gzip.decompress((r/a.phase/'prepared.json.gz').read_bytes()));print(json.dumps([dict(function=v['function'],status=v['status'],stage=v.get('stage'),reason=(v.get('reason')or'')[-600:])for v in prepared]),flush=True)
