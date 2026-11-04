#!/usr/bin/env python3
"""Report anonymous-VMA request curves with separate clocks and native controls."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in plan.items()];timed=checks=admitted=source_calls=0
 for clock in plan['clocks']:
  path=raw/clock/'report.csv.gz'
  if not path.exists():continue
  child=list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())));rows.extend(dict(r,clock=clock,clock_run=clock)for r in child);counts={r['metric']:r['value']for r in child if r['kind']=='count'};timed+=int(counts.get('timed_requests',0));checks+=int(counts.get('boundary_checks',0));admitted+=int(counts.get('admitted_loads',0));source_calls+=sum(r['kind']=='stock_JIT_call'for r in child)
 for clock in plan['clocks']:
  path=raw/clock/'implementation-calls.json.gz'
  if path.exists():rows.extend(dict(kind='original_implementation_call',clock=clock,**r)for r in record(path))
 implementation_calls=sum(int(r['source_calls'])for r in rows if r['kind']=='original_implementation_call')
 if(raw/'clock-input-readback.json.gz').exists():rows.extend(dict(kind='clock_input_readback',**r)for r in record(raw/'clock-input-readback.json.gz'))
 outcomes=[]
 for clock in plan['clocks']:
  for rc in sorted((raw/clock).glob('copy-*/anonmerge-control.rc.gz')):
   code=int(gzip.decompress(rc.read_bytes()));selection=rc.parent/'anonmerge-clock-selection.csv.gz';item=dict(kind='clock_guest_outcome',clock=clock,guest=rc.parent.name,returncode=code,clock_refused=code==4,admission_receipt=(rc.parent/'anonmerge-admission.csv.gz').exists())
   if selection.exists():item.update(next(csv.DictReader(gzip.open(selection,'rt'))))
   outcomes.append(item)
 rows.extend(outcomes)
 if(raw/'partial-readback-controls.json.gz').exists():rows.append(dict(kind='partial_archive_replay',**record(raw/'partial-readback-controls.json.gz')))
 rows.extend(dict(kind='failure',**r)for r in state.get('errors',[]))
 for metric,value in dict(actual_KVM_attempts=state['KVM_boots'],timed_requests=timed,boundary_checks=checks,admitted_loads=admitted,stock_JIT_source_calls=source_calls,original_implementation_calls=implementation_calls,controlled_names=25,new_priced_names=0,clock_refusals=sum(r['clock_refused']for r in outcomes),completed_tsc_guests=sum(r['clock']=='tsc'and r['returncode']==0 for r in outcomes),completed_hpet_guests=sum(r['clock']=='hpet'and r['returncode']==0 for r in outcomes),complete=state['complete']).items():rows.append(dict(kind='count',metric=metric,value=value))
 def span(kind,key,clock,count=None,arm=None,scale=1):
  values=[float(r[key])/scale for r in rows if r['kind']==kind and r.get('clock')==clock and(count is None or r.get('count')==str(count))and(arm is None or r.get('arm')==arm)]
  return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 outcome=[]
 for clock in plan['clocks']:
  values=[float(r['median_ns_per_call'])for r in rows if r['kind']=='incremental_price'and r.get('clock')==clock and r.get('arm')!='native'];ratios=[float(r['ratio'])for r in rows if r['kind']=='incremental_native_comparison'and r.get('clock')==clock]
  outcome.append(clock.upper()+': '+(f'{min(values):.3f}–{max(values):.3f}ns/call ({min(ratios):.3f}–{max(ratios):.3f}x native)'if values else'no completed price'))
 clock_note=f'{sum(r["clock_refused"]for r in outcomes)} pre-admission clock refusals remain; successful guests TSC/HPET={sum(r["clock"]=="tsc"and r["returncode"]==0 for r in outcomes)}/{sum(r["clock"]=="hpet"and r["returncode"]==0 for r in outcomes)}. '
 repair_note='Saved partial-VM replay preserves its incomplete state and three transfers, with zero new guests. 'if(raw/'partial-readback-controls.json.gz').exists()else''
 equal_inputs=sum(r['kind']=='clock_input_readback'and r['byte_equal']for r in rows)
 body_sizes=sorted({r['implementation_jit_bytes']for r in rows if r['kind']=='original_implementation_call'});body_label='original body ('+'/'.join(body_sizes)+' JIT bytes)'if body_sizes else'original body'
 text='Anonymous-VMA request curves (0/1/16/64/256/1,024/4,096/16,384 calls): '+'; '.join(outcome)+f'. TSC request/native ratios are {span("request_native_comparison","ratio","tsc",count=1)}x at one call and {span("request_native_comparison","ratio","tsc",count=16384)}x at16,384 calls. '+clock_note+f'{state["KVM_boots"]} KVM attempts, {admitted} admissions, {timed:,} requests/{checks:,} boundaries and {implementation_calls} captured transfers to the {body_label}; {equal_inputs} cross-clock inputs are byte-equal. Costs include private source-layout graph preparation,loop and test API; no live MM/lifecycle claim. Controlled25/279 and historical traced229/279 remain separate; no agent credit. Shared host, generic extensions/cap2,048 versus upstream256; whole compiled-kernel overhead unmeasured. '+repair_note+f'[CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if not state['complete']:text='Incomplete clock study: '+text
 output=io.StringIO(newline='');writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=output.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
