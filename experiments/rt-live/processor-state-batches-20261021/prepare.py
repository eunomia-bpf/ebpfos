#!/usr/bin/env python3
"""Prepare admitted processor and interrupt state helpers with the complete compiler-unit linker."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n,cohort in [(1283, 'arch_remove_reservations', 'p-address-word-writers-20261021'), (1356, 'fpstate_init_user', 'p-address-word-writers-20261021'), (2109, 'copy_irq_alloc_info', 'p-address-word-writers-20261021'), (2201, 'ioapic_set_alloc_attr', 'p-address-word-writers-20261021'), (5438, 'irq_resend_init', 'p-address-word-writers-20261021'), (5605, 'default_calc_sets', 'p-address-word-writers-20261021')]:
 raw=Path(f'results/{cohort}/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--work',w/'prepare'),('--out',r/'prepare')]:argv[argv.index(flag)+1]=str(v)
argv+=['--component-linker',str(Path('.build/p-retained-address-packets-20261021/after-linker').resolve())]
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
