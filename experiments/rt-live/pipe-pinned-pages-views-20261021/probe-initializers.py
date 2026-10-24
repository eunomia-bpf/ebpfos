#!/usr/bin/env python3
"""Prepare inode-owner and tmpfs initialization bodies from retained compiler units."""
import argparse,gzip,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();w=a.work.resolve();r=a.out.resolve()
w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
u=w/'units';u.mkdir(exist_ok=True);manifest=[]
# An admitted root is not enough when a member of its complete component failed.
closure=json.loads(Path('results/p-required-entry-spans-20261021/after-image-state.json').read_bytes())
closure=[v for v in closure if isinstance(v,dict)and v.get('id')in [15193,15196,15197,15198,18367]]
(r/'deferred-iterator-closure.json.gz').write_bytes(gzip.compress(json.dumps(closure).encode()))
for ident,name in [(13472,'inode_init_owner'),(11443,'shmem_init_inode')]:
 raw=Path(f'results/p-required-entry-spans-20261021/after/units/{ident}.bc.gz').read_bytes()
 ir=gzip.decompress(raw);(u/f'{ident}.bc').write_bytes(ir);(r/f'{ident}-input.bc.gz').write_bytes(raw)
 manifest.append(dict(id=ident,function=name,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
tools=Path('.build/rt-tty-ioctl-batches-20261021-01/query-tools').resolve()
for flag,value in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--tools',tools),('--work',w/'wave-final'),('--out',r/'wave-final')]:
 argv[argv.index(flag)+1]=str(value)
argv+=['--component-linker',str(Path('.build/p-required-entry-spans-20261021/after-compiler/linker').resolve())]
if '--register-entry'in argv:argv[argv.index('--register-entry')+1]=str(tools/'register-entry')
else:argv+=['--register-entry',str(tools/'register-entry')]
q=subprocess.run(argv,capture_output=True,text=True)
(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
(r/'functions.json.gz').write_bytes((r/'wave-final/functions.json.gz').read_bytes())
records=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()))
print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in records]))
