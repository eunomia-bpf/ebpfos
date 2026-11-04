#!/usr/bin/env python3
"""Report every outcome for the selected pure Linux prototype boundary."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in plan.items()];failures=[]
 if(raw/'compiler-results.json.gz').exists():
  for row in record(raw/'compiler-results.json.gz'):
   rows.append(dict(kind='compiler_result',**row))
   if row.get('reason'):
    failures.append(row['reason']);rows.append(dict(kind='first_failure',function=plan['function'],message=row['reason'],owner='SC call bindings'if row['reason'].startswith('bind-prototype:')else'compiler stage',stage=row['reason'].split(':',1)[0]))
 if(raw/'prior-whole-extract.json.gz').exists():rows.append(dict(kind='prior_whole_census',**record(raw/'prior-whole-extract.json.gz')))
 paired=raw/'paired/report.csv.gz'
 if paired.exists():
  paired_rows=list(csv.DictReader(io.StringIO(gzip.decompress(paired.read_bytes()).decode())));rows.extend(paired_rows)
  failures.extend(r.get('reason')or r.get('message')or r.get('status')for r in paired_rows if r.get('kind')in ['failure','compiler_failure']or r.get('kind')=='admission'and r.get('status')!='admitted')
 if state['compiled']and not state['paired_complete']and(raw/'paired.log.gz').exists():
  log=gzip.decompress((raw/'paired.log.gz').read_bytes()).decode(errors='replace');message=' '.join(log.splitlines()[-5:])[-900:];failures.append(message);rows.append(dict(kind='paired_failure',message=message,source='paired.log.gz'))
 if not state['compiled']and not failures:
  path=raw/'compile.log.gz';message=gzip.decompress(path.read_bytes()).decode(errors='replace')[-1500:]if path.exists()else state.get('error','no completed compilation');failures.append(message);rows.append(dict(kind='compiler_failure',message=message))
 for p in sorted((raw/'paired').glob('copy-*/output/*libbpf*')):
  if p.name.endswith('.gz'):
   data=gzip.decompress(p.read_bytes()).decode(errors='replace');rows.append(dict(kind='loader_diagnostic',source=str(p.relative_to(raw)),message=data[-1500:]))
 for key,value in state.items():rows.append(dict(kind='count',metric=key,value=value))
 outcome=('paired timing completed'if state['paired_complete']else'no added price: '+' | '.join(failures)[:800])
 text=f'The unmodified bpf_prog_load_check_attach body, closure-admitted in the prior whole-image census, is retried through the existing pure fixture with compiled-unit linking and prepared-IR composition: {outcome}. Host compilation {int(state["compiled"])}/1; paired timing {int(state["paired_complete"])}/1; actual KVM attempts {state["KVM_boots"]}. The prior stop was incompatible logical source prototype; every new first refusal remains in CSV. This checks a fixture call boundary, not a compiler-only delta or an admission gain; inherited U RQ2 traced coverage stays 229/279 and the controlled cohort has {20+int(state["paired_complete"])}/279 prices. No source optimization, idiom fix or verifier/budget change. Shared host, generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
