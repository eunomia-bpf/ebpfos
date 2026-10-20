#!/usr/bin/env python3
"""Prepare newly closed directory-offset and semaphore initializers."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--with-caller',action='store_true');a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
selected=[(13937,'simple_offset_init'),(5015,'__init_rwsem')]
if a.with_caller:selected.append((12215,'anon_vma_ctor'))
for i,n in selected:
 raw=Path(f'results/p-null-slot-writers-20261020/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 if n=='anon_vma_ctor':
  unit=w/'constructor';unit.mkdir(exist_ok=True)
  (unit/'members').write_text('__init_rwsem\nanon_vma_ctor\n')
  (unit/'units.tsv').write_text('function\tunit\n__init_rwsem\t'+str(u/'5015.bc')+'\nanon_vma_ctor\t'+str(unit/'input.bc')+'\n')
  (unit/'input.bc').write_bytes(ir)
  command=[str(Path('.build/p-null-slot-writers-20261020/after-linker').resolve()),'--compiled-units','--units',str(unit/'units.tsv'),'--members',str(unit/'members'),'--entry',n,'--out',str(unit/'component.bc'),'--graph',str(unit/'graph.tsv')]
  q=subprocess.run(command,capture_output=True,text=True);(r/'compose-constructor-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
  (r/'constructor-graph.tsv.gz').write_bytes(gzip.compress((unit/'graph.tsv').read_bytes()));ir=(unit/'component.bc').read_bytes();(r/'12215-composed.bc.gz').write_bytes(gzip.compress(ir))
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/p-null-slot-writers-20261020/after-types.so').resolve()),('--work',w/'prepare'),('--out',r/'prepare')]:argv[argv.index(flag)+1]=str(v)
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
