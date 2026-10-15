#!/usr/bin/env python3
"""Extract execution, bounded OS differentials and whole-call distributions."""
import argparse,csv,gzip,io,json,re,statistics,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(path):return gzip.decompress(path.read_bytes()).decode()
def table(path):return list(csv.DictReader(io.StringIO(read(path)))) if path.exists() else []
def write(path,rows,fields=None):
 if not rows and not fields:return
 with path.open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=fields or list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 if path.stat().st_size>1_000_000:raise RuntimeError('CSV exceeds repository evidence limit: '+str(path))
def percentile(values,q):
 if not values:return ''
 values=sorted(values);position=(len(values)-1)*q;lo=int(position);hi=min(lo+1,len(values)-1)
 return values[lo]+(values[hi]-values[lo])*(position-lo)
def durations(path,symbol):
 if not path.exists():return []
 # Limit comparison to the final, wholly v2 workload. Updates/grace periods
 # occur in phase1. Both guests use the same function-graph observation.
 pattern=r'([0-9]+(?:\.[0-9]+)?) (ns|us|ms|s)\s+\|\s+(?:'+re.escape(symbol)+r'\(\);|\} /\* '+re.escape(symbol)+r' \*/)'
 scale=dict(ns=1,us=1000,ms=1_000_000,s=1_000_000_000)
 return [float(value)*scale[unit] for value,unit in re.findall(pattern,read(path))]
def clock_sources(pair):
 # Match each member to its actual guest output, including older runs that
 # predate the explicit per-chunk member manifest. A matching image alone
 # cannot establish the clock selected by two independent boots.
 def clock(path):
  if not path.exists():return ''
  matches=re.findall(r'clocksource: Switched to clocksource (\S+)',read(path))
  return matches[-1] if matches else ''
 chunks={};fallback={mode:clock(pair/mode/'kernel.log.gz') for mode in ['native','compiled']}
 for folder in pair.glob('chunk-*'):
  values={mode:clock(folder/mode/'kernel.log.gz') for mode in ['native','compiled']}
  manifest=folder/'members.json.gz'
  if manifest.exists():ids=[str(r['id']) for r in json.loads(gzip.decompress(manifest.read_bytes()))]
  else:
   archive=folder/'compiled-output.tar.gz'
   if not archive.exists():continue
   with tarfile.open(archive,'r:gz') as stream:
    ids={m.name.removeprefix('./').split('/')[0] for m in stream if m.isfile()}
  for uid in ids:chunks[uid]=values
 return chunks,fallback
def main():
 p=argparse.ArgumentParser();p.add_argument('--reports',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--pair',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 reports=json.loads(gzip.decompress(a.reports.read_bytes()));preflight={r['function']:r for r in json.loads(gzip.decompress(a.preflight.read_bytes()))}
 busy={r['function'] for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
 sched={r['function'] for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open()) if r['module']=='kernel/sched'}
 members={r['function']:r for r in json.loads(gzip.decompress((a.pair/'members.json.gz').read_bytes()))}
 clocks,default_clocks=clock_sources(a.pair)
 functions=[];protocols=[];costs=[];summaries=[];operations=[]
 for r in reports:
  symbol=r['function'];row=dict(function=symbol,scheduler=int(symbol in sched),busybox=int(symbol in busy),preparation=r['status'],entry_body_inlined=r.get('entry_body_inlined',''),inline_refusal=r.get('inline_refusal',''),entry_stage='',entry_error='',entry_verified=0,published=0,calls_v1=0,calls_v2=0,running_in_place=0,both_versions_executed=0,workload_window_samples=0,per_call_cost_available=0,differential='not_executed',workload_equal='',switch_during_workload='',protocol_pass='')
  if symbol in preflight:
   pr=list(csv.DictReader(io.StringIO(preflight[symbol].get('result_csv',''))))
   if pr:row.update(entry_stage=pr[0]['stage'],entry_error=pr[0]['result'],entry_verified=int(pr[0]['stage']=='entry_verified'))
  member=members.get(symbol)
  if member:
   uid=str(member['id']);selected_clocks=clocks.get(uid,default_clocks);clock_equal=bool(selected_clocks['native']) and selected_clocks['native']==selected_clocks['compiled'];n=a.pair/'native'/uid;c=a.pair/'compiled'/uid
   nr=table(n/'result.csv.gz');cr=table(c/'result.csv.gz')
   if not nr or not cr:row['differential']='incomplete_guest'
   else:
    nr=nr[0];cr=cr[0];row.update(entry_stage=cr['stage'],entry_error=cr['result'],calls_v1=int(cr['calls_v1']),calls_v2=int(cr['calls_v2']),switch_during_workload=cr['update_during_workload'])
    checks=table(c/'checks.csv.gz');protocol=bool(checks) and all(x['pass']=='1' for x in checks)
    for index,check in enumerate(checks):protocols.append(dict(function=symbol,index=index,**check))
    for op in table(c/'operations.csv.gz'):operations.append(dict(function=symbol,**op))
    phases=['v1','v2','restored']+(['timed'] if 'workload_timed' in cr else [])
    equal=all((n/(phase+'.stdout.gz')).exists() and (c/(phase+'.stdout.gz')).exists() and read(n/(phase+'.stdout.gz'))==read(c/(phase+'.stdout.gz')) for phase in phases)
    statuses=all(x.get('stage')=='completed' and x.get('result')=='0' and x.get('workload_v1')=='0' and x.get('workload_v2')=='0' and x.get('workload_timed','0')=='0' for x in [nr,cr])
    running=row['calls_v1']+row['calls_v2']>0
    published=cr['stage']=='completed'
    row.update(published=int(published),running_in_place=int(running),both_versions_executed=int(row['calls_v1']>0 and row['calls_v2']>0),workload_equal=int(equal),protocol_pass=int(protocol),differential=('pass' if equal and statuses and protocol else 'fail') if running else ('unexercised' if published else 'activation_refused'))
    for arm,folder in [('native',n),('compiled',c)]:
     timing='graph-timed.txt.gz' if 'workload_timed' in cr else 'graph-v2.txt.gz'
     values=durations(folder/timing,symbol)
     summaries.append(dict(function=symbol,arm=arm,bpf_statistics=0 if timing=='graph-timed.txt.gz' else 1,samples=len(values),min_ns=min(values) if values else '',p10_ns=percentile(values,.1),median_ns=percentile(values,.5),p90_ns=percentile(values,.9),p99_ns=percentile(values,.99),max_ns=max(values) if values else ''))
    native,compiled=summaries[-2:]
    row['workload_window_samples']=compiled['samples']
    row['per_call_cost_available']=int(running and clock_equal and bool(native['samples']) and bool(compiled['samples']))
    if running and native['samples'] and compiled['samples']:
     costs.append(dict(function=symbol,scheduler=row['scheduler'],busybox=row['busybox'],native_samples=native['samples'],compiled_samples=compiled['samples'],native_median_ns=native['median_ns'],compiled_median_ns=compiled['median_ns'],median_delta_ns=compiled['median_ns']-native['median_ns'],median_ratio=compiled['median_ns']/native['median_ns'] if native['median_ns'] else '',native_p90_ns=native['p90_ns'],compiled_p90_ns=compiled['p90_ns'],native_p99_ns=native['p99_ns'],compiled_p99_ns=compiled['p99_ns'],native_clock=selected_clocks['native'],compiled_clock=selected_clocks['compiled'],cost_established=int(clock_equal)))
  functions.append(row)
 write(a.out/'functions.csv',functions);write(a.out/'protocols.csv',protocols);write(a.out/'calls.csv',summaries);write(a.out/'costs.csv',costs);write(a.out/'operations.csv',operations)
 counts=[]
 for scope,predicate in [('all',lambda r:True),('scheduler',lambda r:r['scheduler']),('busybox',lambda r:r['busybox'])]:
  selected=[r for r in functions if predicate(r)]
  for metric,value in [('selected_own_admitted',len(selected)),('entry_verified',sum(r['entry_verified'] for r in selected)),('published',sum(r['published'] for r in selected)),('running_in_place',sum(r['running_in_place'] for r in selected)),('both_versions_executed',sum(r['both_versions_executed'] for r in selected)),('peak_concurrent_replacements',int(any(r['published'] for r in selected))),('window_timed_functions',sum(r['workload_window_samples']>0 for r in selected)),('per_call_cost_available',sum(r['per_call_cost_available'] for r in selected)),('differential_failed',sum(r['differential']=='fail' for r in selected)),('unexercised',sum(r['differential']=='unexercised' for r in selected)),('activation_refused',sum(r['differential']=='activation_refused' for r in selected))]:counts.append(dict(scope=scope,metric=metric,value=value))
 write(a.out/'counts.csv',counts)
 costs=[r for r in costs if r['cost_established']]
 if costs:
  write(a.out/'cost-distribution.csv',[dict(measure='per-function median delta ns',functions=len(costs),p10=percentile([r['median_delta_ns'] for r in costs],.1),median=percentile([r['median_delta_ns'] for r in costs],.5),p90=percentile([r['median_delta_ns'] for r in costs],.9),minimum=min(r['median_delta_ns'] for r in costs),maximum=max(r['median_delta_ns'] for r in costs))])
 else:write(a.out/'cost-distribution.csv',[dict(measure='no comparable whole-call cost',functions=0,p10='',median='',p90='',minimum='',maximum='')])
 print(json.dumps(counts),flush=True)
if __name__=='__main__':main()
