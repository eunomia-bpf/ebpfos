#!/usr/bin/env python3
"""Borrow the preceding admitted source entries; every component is loaded anew in KVM."""
import argparse,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
source=Path('results/rt-batch-process-benefit-20261022-01/functions.json.gz');rows=json.loads(gzip.decompress(source.read_bytes()));assert len(rows)==2 and all(v['status']=='emitted'for v in rows)
(a.out/'functions.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(a.out/'source-input.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source),prepared_here=False,entries=2)).encode()));print(json.dumps(dict(selected=2,new_source_guests=0)))
