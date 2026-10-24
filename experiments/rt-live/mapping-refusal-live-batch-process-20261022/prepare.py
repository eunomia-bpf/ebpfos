#!/usr/bin/env python3
"""Reuse current verified components and retain rejected historical mapping objects."""
import argparse,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
source=Path('results/rt-file-sync-state-batch-process-20261022-01/functions.json.gz');rows=json.loads(gzip.decompress(source.read_bytes()));assert len(rows)==20 and all(v['status']=='emitted'for v in rows)
(r/'functions.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(r/'source-input.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source),prepared_here=False,entries=20)).encode()))
base=Path('.build/rt-distinct-components-image-20261018-01/policy-selection/workload/catalogues/catalogs/version-2.json.gz');mapping=json.loads(gzip.decompress(base.read_bytes()));assert {v['function']for v in mapping}=={'__x64_sys_mmap','__x64_sys_munmap'}
bad=[dict(next(v for v in rows if v['function']==n))for n in ['__x64_sys_getresuid','__x64_sys_getgroups']]+mapping
path=w/'bad-catalog.json';path.write_text(json.dumps(bad));(r/'bad-catalog.json.gz').write_bytes(gzip.compress(json.dumps(bad).encode()))
for filename in ['null-lseek-fields.tsv.gz','pipe-to-null-fields.tsv.gz']:(r/filename).write_bytes((source.parent/filename).read_bytes())
print(json.dumps(dict(reused_current_exports=20,historical_rejection_targets=2,new_source_guests=0)))
