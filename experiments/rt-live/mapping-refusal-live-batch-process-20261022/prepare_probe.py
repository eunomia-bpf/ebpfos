#!/usr/bin/env python3
"""Reuse four admitted source entries; publication verifies every component again."""
import argparse,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
source=Path('results/rt-file-sync-state-batch-process-20261022-01/functions.json.gz');rows=json.loads(gzip.decompress(source.read_bytes()));rows=[v for v in rows if v['function']in ['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality']];assert len(rows)==4 and all(v['status']=='emitted'for v in rows)
(a.out/'functions.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(a.out/'source-input.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source),prepared_here=False,entries=4)).encode()));print(json.dumps(dict(selected=4,new_source_guests=0)))
