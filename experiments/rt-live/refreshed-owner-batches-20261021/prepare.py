#!/usr/bin/env python3
"""Prepare refreshed state-owner functions with the complete compiler-unit linker."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n,cohort in [(2986, 'tasklet_setup', 'p-address-word-writers-20261021'), (2988, 'tasklet_init', 'p-address-word-writers-20261021'), (7115, 'ring_buffer_set_clock', 'p-address-word-writers-20261021'), (8784, 'set_callee_state', 'p-address-word-writers-20261021'), (15721, 'dec_vli', 'p-address-word-writers-20261021'), (18897, 'devres_node_init', 'p-address-word-writers-20261021'), (20495, 'klist_init', 'p-address-word-writers-20261021')]:
 raw=Path(f'results/{cohort}/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--work',w/'prepare'),('--out',r/'prepare')]:argv[argv.index(flag)+1]=str(v)
argv+=['--component-linker',str(Path('.build/p-retained-address-packets-20261021/after-linker').resolve())]
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
