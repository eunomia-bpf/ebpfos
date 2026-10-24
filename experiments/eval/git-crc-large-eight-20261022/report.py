#!/usr/bin/env python3
"""Keep conditional eight-caller benefit, costs and native controls separate."""
import argparse,csv,gzip,importlib.util,io,json,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'proposal-plan.json.gz');state=record(raw/'state.json.gz');rows=[]
 if state['complete']and(raw/'resident/plan.json.gz').exists():
  path=HERE.parent/'git-crc-eight-reuse-20261021/report.py';spec=importlib.util.spec_from_file_location('large_eight_reader',path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
  with tempfile.TemporaryDirectory(prefix='wk-large-eight-reader-',dir='/var/tmp')as directory:
   reader.report(raw/'resident',Path(directory));text=(Path(directory)/'analysis.md').read_text();rows=list(csv.DictReader((Path(directory)/'results.csv').open()))
  (raw/'executed-resident-reader.py.gz').write_bytes(gzip.compress(path.read_bytes()))
 else:
  child=record(raw/'resident/state.json.gz')if(raw/'resident/state.json.gz').exists()else state
  text='The predeclared 16MiB uniform eight-caller CRC evaluation is incomplete: '+child.get('error',child['phase'])+'. Qualification decisions in CSV await complete ledger readback; final two-copy benefit and native comparisons are pending.\n'
  for path in sorted(raw.glob('resident/uniform-large-*/decision.csv.gz')):
   with gzip.open(path,'rt')as stream:rows.extend(dict(kind='pending_qualification',copy=path.parent.name.rsplit('-',1)[1],**r)for r in csv.DictReader(stream))
  if(raw/'first-future-controls.json.gz').exists():
   first=record(raw/'first-future-controls.json.gz');rows.extend(dict(kind='completed_copy_future',copy=1,metric=k,value=v)for k,v in first.items()if k!='copy')
   text=text.rstrip()+f' Copy1 observed savings {first["savings_ns"]/1e9:.2f}s and bounded episode net {first["bounded_episode_net_ns"]/1e9:.2f}s; its future batch ratios are {first["future_native_ratio"]["base"]:.3f}x native source/{first["future_native_ratio"]["builtin"]:.3f}x zlib.\n'
  rows.append(dict(kind='pending_guest_state',**child))
 if(raw/'fixtures/pack-fixtures.json.gz').exists():rows.append(dict(kind='fixture',**record(raw/'fixtures/pack-fixtures.json.gz')['uniform']))
 if(raw/'fixture-cost.json.gz').exists():rows.append(dict(kind='fixture_construction_cost',**record(raw/'fixture-cost.json.gz')))
 rows.extend(dict(kind='large_workload_protocol',metric=k,value=v)for k,v in plan.items())
 rows.append(dict(kind='parent_run_state',**state))
 text=text.rstrip()+f' Fixture construction is charged; compressed raw `{raw.relative_to(ROOT)}/` uses external backing `{plan["raw_backing"]}`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
