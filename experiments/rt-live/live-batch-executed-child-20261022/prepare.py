#!/usr/bin/env python3
"""Select the nine admitted original-C entries from the preceding finite source run."""
import argparse,gzip,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
source=Path('results/rt-resource-query-source-batches-20261022-01/functions.json.gz');rows=json.loads(gzip.decompress(source.read_bytes()));rows=[v for v in rows if v['status']=='emitted'];assert len(rows)==9
(a.out/'functions.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(a.out/'source-input.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source),selected=9,prepared_here=False)).encode()))
print(json.dumps(dict(selected=9,source=str(source),new_source_guests=0)))
