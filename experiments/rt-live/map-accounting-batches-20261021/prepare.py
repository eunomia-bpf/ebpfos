#!/usr/bin/env python3
"""Prepare wait initializers, operations-table accounting and dynamic-pointer queries."""
import argparse,gzip,json,subprocess,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
w,r=a.work.resolve(),a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);u=w/'units';u.mkdir(exist_ok=True)
manifest=[]
for i,n in [(9219,'htab_map_mem_usage'),(9409,'ringbuf_map_mem_usage'),(9924,'bpf_struct_ops_map_mem_usage'),(9385,'queue_stack_map_mem_usage'),(8520,'bpf_map_offload_map_mem_usage'),(4861,'__init_waitqueue_head'),(4862,'__init_swait_queue_head'),(8857,'bpf_dynptr_is_null'),(8858,'bpf_dynptr_is_rdonly'),(8860,'bpf_dynptr_size')]:
 raw=Path(f'results/p-incoming-record-bits-20261020/after/units/{i}.bc.gz').read_bytes();ir=gzip.decompress(raw)
 (r/f'{i}-input.bc.gz').write_bytes(raw);(u/f'{i}.bc').write_bytes(ir)
 manifest.append(dict(id=i,function=n,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
for flag,v in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/p-incoming-record-bits-20261020/after-types.so').resolve()),('--work',w/'prepare'),('--out',r/'prepare')]:argv[argv.index(flag)+1]=str(v)
q=subprocess.run(argv,capture_output=True,text=True);(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
