#!/usr/bin/env python3
"""Publish the compact full-cohort request curves and per-function prices."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()));rows=[];source=raw/'cohort/report.csv.gz'
 if source.exists():
  rows=list(csv.DictReader(io.StringIO(gzip.decompress(source.read_bytes()).decode())));text=gzip.decompress((raw/'cohort/analysis.md.gz').read_bytes()).decode().strip()+f' Orchestration raw `{raw.relative_to(ROOT)}/`.\n'
 else:text=f'Complete witnessed TSC cohort has no completed measurement table; actual KVM attempts {state["KVM_boots"]}, first failure {state.get("error",state["phase"])}. Coverage remains22/279; no new agent decision or credit. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 for metric,value in state.items():rows.append(dict(kind='cohort_orchestration',metric=metric,value=value))
 if(raw/'clock-refusal-controls.json.gz').exists():rows.append(dict(json.loads(gzip.decompress((raw/'clock-refusal-controls.json.gz').read_bytes())),kind='clock_refusal_controls'))
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
