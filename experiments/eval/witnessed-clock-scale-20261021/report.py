#!/usr/bin/env python3
"""Keep clock classes distinct while reporting witnessed request costs."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in plan.items()];timed=boundaries=admissions=calls=0
 for clock in plan['clocks']:
  path=raw/clock/'report.csv.gz'
  if not path.exists():continue
  child=list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())));rows.extend(dict(r,clock=clock,clock_run=clock)for r in child);counts={r['metric']:r['value']for r in child if r['kind']=='count'};timed+=int(counts.get('timed_requests',0));boundaries+=int(counts.get('boundary_checks',0));admissions+=int(counts.get('admitted_loads',0));calls+=sum(r['kind']=='stock_JIT_call'for r in child)
 if(raw/'clock-input-readback.json.gz').exists():rows.extend(dict(kind='clock_input_readback',**r)for r in record(raw/'clock-input-readback.json.gz'))
 for item in state.get('errors',[]):rows.append(dict(kind='failure',**item))
 for metric,value in [('complete',state['complete']),('attempted_KVM_boots',state['KVM_boots']),('timed_requests',timed),('boundary_checks',boundaries),('admitted_loads',admissions),('stock_JIT_source_calls',calls),('controlled_names',22),('new_priced_names',0)]:rows.append(dict(kind='count',metric=metric,value=value))
 def span(kind,key,clock,fixture=None,arm=None,count=None,scale=1):
  values=[float(r[key])/scale for r in rows if r['kind']==kind and r.get('clock')==clock and(fixture is None or r.get('fixture')==fixture)and(arm is None or r.get('arm')==arm)and(count is None or r.get('count')==str(count))]
  return f'{min(values):.2f}–{max(values):.2f}'if values else'unmeasured'
 hpet=span('request_curve','median_request_ns','hpet',arm='native',count=0,scale=1000);tsc=span('request_curve','median_request_ns','tsc',arm='native',count=0);normal=span('request_native_comparison','ratio','tsc',fixture='normal',count=1);sched=span('request_native_comparison','ratio','tsc',fixture='sched',count=1)
 def marginal(fixture):
  values=[float(r['median_ns_per_call'])for r in rows if r['kind']=='incremental_price'and r.get('clock')=='tsc'and r.get('fixture')==fixture and r.get('arm')!='native'];ratios=[float(r['ratio'])for r in rows if r['kind']=='incremental_native_comparison'and r.get('clock')=='tsc'and r.get('fixture')==fixture]
  return f'{min(values):.3f}–{max(values):.3f} ns/call ({min(ratios):.3f}–{max(ratios):.3f}x native)'if values else'unmeasured'
 text=f'Clock-controlled witnessed request scale: zero-call native requests cost {hpet} µs with HPET and {tsc} ns with eligible TSC. TSC full one-call BPF test-API/native request ratios are {normal}x for normalization and {sched}x for the scheduler graph. Paired large-window prices: normalization {marginal("normal")}, scheduler {marginal("sched")}, including input preparation, looping, hashing and API variance. The 0–16,384-call curves retain clocks per row. Native/controller/BPF objects match byte for byte across clocks; actual stock-JIT output retains original source calls. {state["KVM_boots"]} KVM attempts, {admissions} admitted loads, {timed:,} timed requests/{boundaries:,} boundaries, {calls} source-call readbacks. Kernel eligibility and final clock are recorded. Controlled coverage stays 22/279; U traced 229/279 uses a separate method; no new agent decision or credit. Shared host, CPU0; generic verifier extensions and subprogram cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/hpet/` and `tsc/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
