#!/usr/bin/env python3
"""Record the contract-change hypothesis and the actual frozen-snapshot outcome."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE;spec=importlib.util.spec_from_file_location('contract_refresh_base',HERE.parent/'witnessed-linked-bodies-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,destination)
 with(destination/'results.csv').open()as stream:rows=list(csv.DictReader(stream))
 rows.append(dict(kind='selection',metric='expected_boundary_change',value='P eab1807338 composes required non-null/trusted object contracts; prior failure was fixed memory erasing typed write authority; no isolated causal-commit claim'))
 cursor=raw;visited=set()
 while cursor not in visited:
  visited.add(cursor);identity=cursor/'compiler-snapshot/identity.json.gz'
  if identity.exists():
   context=json.loads(gzip.decompress(identity.read_bytes()))
   for key in ['source_key','source_key_after']:rows.append(dict(kind='snapshot',metric=key,value=context.get(key,'not recorded'),raw=str(cursor.relative_to(ROOT))))
  previous=json.loads(gzip.decompress((cursor/'plan.json.gz').read_bytes())).get('baseline_run')
  if not previous:break
  cursor=Path(previous)
 text=(destination/'analysis.md').read_text().replace('packaging attempts,','retained attempts,').replace('This changes the compiler snapshot and measurement packaging, so it is not a compiler-only timing delta; Linux source, input cases, loop, hashing and test-API protocol stay fixed.','The measurement packaging and input recipe match the preceding linked-body attempt; the compiler snapshot changed after P’s required/non-null trusted-contract update. Concurrent compiler work prevents attribution to one commit. Linux source, input cases, loop, hashing and test-API protocol stay fixed.')
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000 and len(text.strip().splitlines())==1
 (destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-contract-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
