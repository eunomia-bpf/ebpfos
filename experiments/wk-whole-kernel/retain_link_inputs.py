#!/usr/bin/env python3
"""Keep generated compressed phase inputs ahead of legacy source pruning."""
import argparse,gzip,json,time
from pathlib import Path
FILES=['functions.tsv.gz','source-functions.tsv.gz','per-function.jsonl.gz','field-authority.tsv.gz','identity.json.gz','summary.json.gz','compiler-checkpoint.json.gz','compilation-only.jsonl.gz','auxiliary-functions.jsonl.gz']
def capture(source,out):
    out.mkdir(parents=True,exist_ok=True);seen={}
    while True:
        for directory in ['units','objects']:
            target=out/directory;target.mkdir(exist_ok=True)
            for path in(source/directory).glob('*.gz'):
                destination=target/path.name
                if destination.exists():continue
                try:data=path.read_bytes();gzip.decompress(data)
                except (EOFError,OSError):continue
                destination.write_bytes(data)
        for name in FILES:
            path=source/name
            if not path.exists():continue
            info=path.stat();key=(info.st_size,info.st_mtime_ns)
            if seen.get(name)==key:continue
            try:data=path.read_bytes();gzip.decompress(data)
            except (EOFError,OSError):continue
            (out/name).write_bytes(data);seen[name]=key
        final=out/'per-function.jsonl.gz'
        if final.exists()and(out/'field-authority.tsv.gz').exists():
            rows=[json.loads(x)for x in gzip.decompress(final.read_bytes()).splitlines()]
            if len(rows)==20965 and all(not r['compiled']or((out/'units'/(str(r['id'])+'.bc.gz')).exists()and(out/'objects'/(str(r['id'])+'.o.gz')).exists())for r in rows):
                (out/'complete.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source),originals=len(rows),canonical_inputs_copied=0,reason='Generated per-function outputs remain needed after source admission')).encode()));return
        time.sleep(5)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();capture(a.source.resolve(),a.out.resolve())
