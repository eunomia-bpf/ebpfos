#!/usr/bin/env python3
"""Prepare address-valued state initializers from the compiler handoff."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n in [(9403,'ringbuf_map_get_next_key'),(9405,'ringbuf_map_update_elem'),(9406,'ringbuf_map_delete_elem'),(9846,'arena_map_check_btf'),(9850,'arena_map_mem_usage'),(2108,'init_irq_alloc_info'),(7873,'set_named_trigger_data'),(12964,'cdev_set_parent'),(15153,'sg_miter_start'),(15167,'__sg_page_iter_start'),(18898,'devres_set_node_dbginfo'),(19938,'cpufreq_generic_init'),(20403,'freader_init_from_mem'),(20493,'klist_iter_init')]:
 raw=Path(f'results/p-incoming-record-bits-20261020/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/p-incoming-record-bits-20261020/after-types.so').resolve()),('--work',w/'prepare'),('--out',r/'prepare')]:argv[argv.index(flag)+1]=str(v)
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
