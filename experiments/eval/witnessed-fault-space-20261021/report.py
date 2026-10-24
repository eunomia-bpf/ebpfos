#!/usr/bin/env python3
"""Report witnessed scalar address-classification prices with separate clocks."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in plan.items()];timed=checks=admitted=source_calls=0
 for clock in plan['clocks']:
  path=raw/clock/'report.csv.gz'
  if not path.exists():continue
  child=list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())));rows.extend(dict(r,kind='clock_count'if r['kind']=='count'else r['kind'],clock=clock,clock_run=clock)for r in child);counts={r['metric']:r['value']for r in child if r['kind']=='count'};timed+=int(counts.get('timed_requests',0));checks+=int(counts.get('boundary_checks',0));admitted+=int(counts.get('admitted_loads',0));source_calls+=sum(r['kind']=='stock_JIT_call'for r in child)
 if(raw/'clock-input-readback.json.gz').exists():rows.extend(dict(kind='clock_input_readback',**r)for r in record(raw/'clock-input-readback.json.gz'))
 if(raw/'prior-paired.csv.gz').exists():
  prior=list(csv.DictReader(gzip.open(raw/'prior-paired.csv.gz','rt')));rows.extend(dict(kind='prior_native_price',copy=r['copy'],clock='hpet',ns_per_call=r['ns_per_call'],scope='earlier paired controller on0/1024/4096/16384 grid;unchanged source/native bodies;price includes recipe,loop and API')for r in prior if r['kind']=='call_price'and r['arm']=='native')
 if(raw/'prior-diagnostic-manifest.csv.gz').exists():rows.extend(dict(kind='prior_compiler_diagnostic',**r)for r in csv.DictReader(gzip.open(raw/'prior-diagnostic-manifest.csv.gz','rt')))
 outcomes=[]
 for clock in plan['clocks']:
  for rc in sorted((raw/clock).glob('copy-*/faultspace-control.rc.gz')):
   code=int(gzip.decompress(rc.read_bytes()));selection=rc.parent/'faultspace-clock-selection.csv.gz';item=dict(kind='clock_guest_outcome',clock=clock,guest=rc.parent.name,returncode=code,clock_refused=code==4,admission_receipt=(rc.parent/'faultspace-admission.csv.gz').exists())
   if selection.exists():item.update(next(csv.DictReader(gzip.open(selection,'rt'))))
   outcomes.append(item)
 rows.extend(outcomes)
 rows.extend(dict(kind='failure',**r)for r in state.get('errors',[]))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 manifest=raw/'untimed/manifest.csv.gz'
 if manifest.exists():rows.extend(dict(kind='compiler_outcome',**r)for r in csv.DictReader(gzip.open(manifest,'rt')))
 if(raw/'native.csv.gz').exists():
  native=list(csv.DictReader(gzip.open(raw/'native.csv.gz','rt')));rows.extend(dict(kind='native_control_count',metric=kind,value=sum(r['kind']==kind for r in native))for kind in ['boundary','driver'])
 for metric,value in dict(actual_KVM_attempts=state['KVM_boots'],timed_requests=timed,boundary_checks=checks,admitted_loads=admitted,stock_JIT_source_calls=source_calls,controlled_names=27 if any(r['kind']=='incremental_native_comparison'for r in rows)else 26,new_priced_names=int(any(r['kind']=='incremental_native_comparison'for r in rows)),native_host_checks=state.get('native_checked',0),clock_refusals=sum(r['clock_refused']for r in outcomes),completed_tsc_guests=sum(r['clock']=='tsc'and r['returncode']==0 for r in outcomes),completed_hpet_guests=sum(r['clock']=='hpet'and r['returncode']==0 for r in outcomes),complete=state['complete']).items():rows.append(dict(kind='count',metric=metric,value=value))
 def span(kind,key,clock,count=None,arm=None,scale=1):
  values=[float(r[key])/scale for r in rows if r['kind']==kind and r.get('clock')==clock and(count is None or r.get('count')==str(count))and(arm is None or r.get('arm')==arm)]
  return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 outcome=[]
 for clock in plan['clocks']:
  values=[float(r['median_ns_per_call'])for r in rows if r['kind']=='incremental_price'and r.get('clock')==clock and r.get('arm')!='native'];ratios=[float(r['ratio'])for r in rows if r['kind']=='incremental_native_comparison'and r.get('clock')==clock]
  native=[float(r['median_ns_per_call'])for r in rows if r['kind']=='incremental_price'and r.get('clock')==clock and r.get('arm')=='native']
  native_note=f'; native {min(native):.3f}–{max(native):.3f}ns'if native else''
  outcome.append(clock.upper()+': '+(f'{min(values):.3f}–{max(values):.3f}ns/call ({min(ratios):.3f}–{max(ratios):.3f}x native{native_note})'if values else'no completed price'))
 clock_note=f'{sum(r["clock_refused"]for r in outcomes)} pre-admission clock refusal(s) retained; successful guests TSC/HPET={sum(r["clock"]=="tsc"and r["returncode"]==0 for r in outcomes)}/{sum(r["clock"]=="hpet"and r["returncode"]==0 for r in outcomes)}. '
 equal_inputs=sum(r['kind']=='clock_input_readback'and r['byte_equal']for r in rows)
 prior_native=[float(r['ns_per_call'])for r in rows if r['kind']=='prior_native_price'];prior_note=f'Earlier paired-controller native prices {min(prior_native):.3f}–{max(prior_native):.3f}ns remain separate. 'if prior_native else''
 body_sizes=sorted({r['source_jit_bytes']for r in rows if r['kind']=='stock_JIT_call'});body_label='original body ('+'/'.join(body_sizes)+' JIT bytes)'if body_sizes else'original body'
 priced=any(r['kind']=='incremental_native_comparison'for r in rows)
 text='Witnessed fault_in_kernel_space uses16 fixed numeric-address classes spanning user/kernel and the excluded vsyscall page;the unchanged canonical body never dereferences an address. Request curves (0/1/16/64/256/1,024/4,096/16,384 calls): '+'; '.join(outcome)+f'. TSC request/native ratios are {span("request_native_comparison","ratio","tsc",count=1)}x at one call and {span("request_native_comparison","ratio","tsc",count=16384)}x at16,384 calls. '+clock_note+f'{state["KVM_boots"]} KVM attempts,{admitted} admissions,{timed:,} requests/{checks:,} boundaries and {source_calls} captured call sites targeting the {body_label}; {equal_inputs} cross-clock inputs are byte-equal. Native host controls check {state.get("native_checked",0):,} cases independently. Costs include scalar recipe,loop and test API;controlled coverage is {27 if priced else 26}/279, while concurrent coverage remains26/279. No agent credit or application-benefit claim. Shared host,generic verifier extensions/cap2,048 versus upstream256;whole compiled-kernel overhead unmeasured. '+f'[CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 text=text.replace('uses16','uses 16').replace(';the','; the').replace('at16,384','at 16,384').replace('attempts,','attempts, ').replace('admissions,','admissions, ').replace('and{source','and {source').replace('transfers','transfers').replace(';{equal','; {equal').replace('check{state','check {state').replace('API;controlled','API; controlled').replace('is{27','is {27').replace('else 26','else 26').replace('coverage remains26','coverage remains 26').replace('host,generic','host, generic').replace('cap2,048 versus upstream256','cap 2,048 versus upstream 256').replace('256;whole','256; whole')

 if(raw/'prior-diagnostic.json.gz').exists():
  diagnostic=record(raw/'prior-diagnostic.json.gz');text=text.rstrip()+f' Known get_rr_interval_rt SC argument-packet stop reproduced before KVM; no price; raw `{diagnostic["raw"]}/`.\n'
 if not state['complete']:text='Incomplete clock study: '+text
 output=io.StringIO(newline='');writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=output.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
