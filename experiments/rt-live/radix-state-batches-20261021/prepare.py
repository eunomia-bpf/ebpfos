#!/usr/bin/env python3
"""Prepare RCU state mutations and candidate entry interfaces."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n,cohort in [(20684,'radix_tree_node_ctor','p-qualified-record-padding-20261021'),(6955,'ftrace_init_trace_array','p-self-record-contracts-20261021'),(14486,'init_once.15498','p-self-record-contracts-20261021'),(5931,'rcu_segcblist_add_len','p-qualified-record-padding-20261021'),(5932,'rcu_segcblist_inc_len','p-qualified-record-padding-20261021'),(5934,'rcu_segcblist_disable','p-qualified-record-padding-20261021'),(5944,'rcu_segcblist_insert_count','p-qualified-record-padding-20261021')]:
 raw=Path(f'results/{cohort}/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/p-qualified-record-padding-20261021/after-types.so').resolve()),('--work',w/'prepare'),('--out',r/'prepare')]:argv[argv.index(flag)+1]=str(v)
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
