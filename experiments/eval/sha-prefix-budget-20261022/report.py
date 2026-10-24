#!/usr/bin/env python3
"""Report recorded-price scenarios without turning projections into savings."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(run,dest=None):
 run=Path(run).absolute();dest=Path(dest or HERE);dest.mkdir(parents=True,exist_ok=True);plan=record(run/'plan.json.gz');decisions=list(csv.DictReader(gzip.open(run/'decisions.csv.gz','rt')));rows=[]
 for r in decisions:rows.append(dict(kind='budget_replay',**r))
 for charge in plan['charges']:rows.append(dict(kind='observed_fee',source=charge['source'],value=charge['ns'],metric='wall_ns',scope='recorded execution prefix;concurrent guests charged once;final archive/report/audit excluded'))
 for key,value in dict(scenarios=len(decisions),source_copies=2,source_batches_per_cell=40,observed_fee_ns=plan['fee_ns'],missing_unchanged_control_scenarios=sum(r['unchanged_control_present']=='0'for r in decisions),new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0).items():rows.append(dict(kind='count',metric=key,value=value))
 selected=[r for r in decisions if r['workers']in ['8','16']and r['horizon']=='8192']
 def span(field,scale=1):
  values=[int(r[field])/scale for r in selected if r[field]];return f'{min(values):.2f}–{max(values):.2f}'if values else'unavailable'
 jobs=[int(r['projected_prefix_break_even_jobs'])for r in selected if r['projected_prefix_break_even_jobs']];break_even=f'{min(jobs):,}–{max(jobs):,}'if jobs else'unavailable'
 target=[r for r in decisions if r['workers']in ['8','16']];rejected=sum(r['fee_covered']=='0'for r in target)
 text=(f'Retrospective SHA wall-time budget replay charges {plan["fee_ns"]/1e9:.3f}s recorded execution prefixes from {len(plan["charges"])} evaluation attempts; concurrent guests are charged once and setup/receipt failures remain included. At eight/sixteen callers, an 8,192-job horizon projects only {span("original_only_credit_ns",1e9)}s original-only credit and {span("projected_net_ns",1e9)}s net after this prefix; {rejected}/{len(target)} tested 1,024/8,192-job cells fail the cost rule. Projected prefix break-even is {break_even} jobs, before further qualification or rollout costs. CSV keeps all 20 scenarios at 1/2/4/8/16 callers, signed differences and 40 paired batches per cell, using floor(batch/workers) and the upper median. Unchanged-replacement control timing is missing, so these are optimistic scenarios, not qualified keeps or observed payback. Source final archival/report/audit work, earlier SHA search/development, planning, replay/reporting and billing remain unpriced. Zero new KVM runs, agent decisions or savings credit. '
        f'[CSV](results.csv); raw `results/{run.name}/`.\n')
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data);(run/'report.csv.gz').write_bytes(gzip.compress(data));(run/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.run,a.report_dir)
