#!/usr/bin/env python3
"""Read eleven fixed pure/void fixtures with the same interleaved scale protocol."""
import argparse,csv,gzip,importlib.util,io,json,statistics,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[];summaries=[];boots=attempts=requests=boundaries=0;interleaved=8
 if(raw/'compiler-identity.json.gz').exists():
  identity=record(raw/'compiler-identity.json.gz')
  rows.append(dict(kind='compiler',source_key=identity['source_key'],source_key_after=identity.get('source_key_after','not recorded'),git=identity['git'],tools=len(identity['compiler']),stable=(identity['source_key']==identity['source_key_after'])if 'source_key_after'in identity else'not recorded'))
  before=record(ROOT/'results/wk-eval-compiler-20261020-03/identity.json.gz')
  rows.extend(dict(kind='compiler_tool_delta',tool=name,before=before['compiler'].get(name,''),after=identity['compiler'].get(name,''),changed=before['compiler'].get(name)!=identity['compiler'].get(name))for name in sorted(set(before['compiler'])|set(identity['compiler'])))
 for target in plan['targets']:
  label=target['label'];child=raw/label;paired=child/'paired';ok=False
  if not(child/'commands.json.gz').exists():continue
  stages=record(child/'commands.json.gz');failed=[v for v in stages if v['returncode']]
  derived=ROOT/'.build/wk-whole-kernel/untimed-scale-readback'/raw.name/label
  replay=subprocess.run([sys.executable,str(HERE.parent/'witnessed-paired-scale-20261020/report.py'),str(child),'--report-dir',str(derived)],cwd=ROOT,capture_output=True)
  (child/'fresh-reader.log.gz').write_bytes(gzip.compress(replay.stdout+replay.stderr));rows.append(dict(kind='fresh_child_reader',function=target['function'],returncode=replay.returncode))
  rows.extend(dict(kind='stage',function=target['function'],fixture=label,**v)for v in stages)
  child_boots=len(list(paired.glob('copy-*/control.rc.gz')));boots+=child_boots
  if(paired/'state.json.gz').exists():attempts+=record(paired/'state.json.gz')['KVM_boots']
  if(child/'report.csv.gz').exists():
   detail=table(child/'report.csv.gz');rows.extend(dict(function=target['function'],fixture=label,**r)for r in detail if r['kind']!='count')
   counts={r['metric']:r['value']for r in detail if r['kind']=='count'}
   ok=not failed and replay.returncode==0 and child_boots==2 and any(r['kind']=='call_price'for r in detail)
   if ok:
    requests+=int(counts['timed_requests']);boundaries+=int(counts['boundary_checks']);b=[float(r['ns_per_call'])for r in detail if r['kind']=='call_price'and r['arm']!='native'];n=[float(r['ns_per_call'])for r in detail if r['kind']=='call_price'and r['arm']=='native'];ratio=[float(r['ratio'])for r in detail if r['kind']=='ratio_native'];summaries.append(f'{target["function"]}: {min(b):.3f}–{max(b):.3f}ns BPF versus {min(n):.3f}–{max(n):.3f}ns native ({min(ratio):.3f}–{max(ratio):.3f}x)')
    interleaved+=1
  if not ok:
   log=next((child/(v['stage']+'.log.gz')for v in failed),raw/(label+'.log.gz'));message=gzip.decompress(log.read_bytes()).decode(errors='replace')if log.exists()else'missing completed reader output';rows.append(dict(kind='actual_failure',function=target['function'],stage=failed[0]['stage']if failed else'wrapper',message=message[-5000:]));summaries.append(target['function']+': no completed 16,384-call price')
 # A compact common-protocol cohort makes the nineteen prices comparable in one CSV.
 cohort=[dict(r,source_run=str(raw.relative_to(ROOT)),compiler_source_key=identity['source_key'])for r in rows if r['kind']=='call_price']
 for previous in plan.get('prior_price_runs',[str(ROOT/'results/wk-witnessed-leaf-refresh-20261021-01'),str(ROOT/'results/wk-witnessed-untimed-scale-20261021-01')]):
  previous=Path(previous);context=record(previous/'compiler-identity.json.gz');cohort.extend(dict(r,source_run=str(previous.relative_to(ROOT)),compiler_source_key=context['source_key'])for r in table(previous/'report.csv.gz')if r['kind']=='call_price')
 native={(r['function'],r['copy']):float(r['ns_per_call'])for r in cohort if r['arm']=='native'}
 for r in cohort:rows.append(dict(kind='cohort_call_price',function=r['function'],copy=r['copy'],arm=r['arm'],ns_per_call=r['ns_per_call'],ratio_native=float(r['ns_per_call'])/native[(r['function'],r['copy'])],source_run=r['source_run'],compiler_source_key=r['compiler_source_key'],scope='same untimed16384-minus4096-call protocol; per-run compiler keys retained; fixtures and loaded copies differ'))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in [('completed_KVM_boots',boots),('attempted_KVM_boots',attempts),('timed_requests',requests),('boundary_checks',boundaries),('priced_names',19),('denominator',279),('priced_at16384',19),('interleaved_at16384',interleaved),('cohort_functions',len({r['function']for r in cohort})),('stock_JIT_source_calls',sum(int(r['source_calls'])for r in rows if r['kind']=='stock_jit_call')),('complete',state['complete'])])
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 prices=[float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']!='native'];ratios=[float(r['ratio'])for r in rows if r['kind']=='ratio_native']
 span=f'{min(prices):.3f}–{max(prices):.3f}ns BPF per call, {min(ratios):.3f}–{max(ratios):.3f}x native'if prices else'no completed prices'
 text=f'Eleven preselected scalar/void functions with unchanged Linux IR and fixed recipes use untimed 16,384-call windows and adjacent native controls: {span}; CSV consolidates completed common-protocol prices and retains any failures. {boots} completed KVM guests ({attempts} attempted), {requests:,} matched timed requests, {boundaries:,} boundaries and '+str(sum(int(r['source_calls'])for r in rows if r['kind']=='stock_jit_call'))+f' retained stock-JIT source calls. Two guests per successful function each balance three identical separately loaded BPF copies and native requests; prices use 16,384-minus-4,096-call windows over 16 replays. Coverage remains 19/279 names; {interleaved}/19 now use this interleaved protocol at 16,384 calls. Costs include recipe, loop, hashing and test API, including overhead for trivial functions; no isolated call-binding cost or causal compiler speedup. Shared host; canonical generic verifier extensions and subprogram cap 2,048 versus upstream 256, limits unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'

 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
