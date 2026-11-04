#!/usr/bin/env python3
"""Keep complete and partial clock cohorts separate when deriving thresholds."""
import argparse,collections,csv,gzip,io,json
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[];groups=collections.defaultdict(list);prices=collections.defaultdict(list);marginals=collections.defaultdict(list);positive=plan['counts'][1:];expected={(str(c),a)for c in plan['copies']for a in plan['arms']};source_cells=0
 for label in plan['labels']:
  source=list(csv.DictReader(gzip.open(raw/(label+'.csv.gz'),'rt')));cells=0
  for r in source:
   clock=r.get('clock')or'tsc';key=(label,clock,r.get('function',''))
   if r['kind']=='request_native_comparison':groups[key].append(r);cells+=1
   elif r['kind']=='incremental_price'and r['arm']!='native':prices[key].append(r)
   elif r['kind']=='incremental_native_comparison':marginals[key].append(r)
  rows.append(dict(kind='source_snapshot',source=label,snapshot=label+'.csv.gz',request_ratio_cells=cells));source_cells+=cells
 for(label,clock,function),data in sorted(groups.items()):
  cells={(int(r['count']),r['copy'],r['arm']):r for r in data}
  if len(cells)!=len(data):raise ValueError('duplicated request instance')
  instances={(r['copy'],r['arm'])for r in data};complete=instances==expected
  if not instances or not instances<=expected or {int(r['count'])for r in data}!=set(plan['counts'])or set(cells)!={(c,copy,arm)for c in plan['counts']for copy,arm in instances}:raise ValueError('incomplete request grid')
  values={c:[Decimal(cells[c,copy,arm]['ratio'])for copy,arm in instances]for c in positive};copies=len({c for c,a in instances});row=dict(kind='function_clock',source=label,function=function,clock=clock,complete=complete,loaded_instances=len(instances),guest_copies=copies,first_tested_count=1,largest_tested_count=positive[-1],one_call_ratio_min=min(values[1]),one_call_ratio_max=max(values[1]),largest_count_ratio_min=min(values[positive[-1]]),largest_count_ratio_max=max(values[positive[-1]]),scope='six-instance complete population'if complete else'partial observed instances;diagnostic only')
  for percent in plan['threshold_percent']:
   limit=1+Decimal(percent)/100;row['first_tested_count_all_later_at_most_'+str(percent)+'pct_overhead']=next((c for i,c in enumerate(positive)if all(max(values[later])<=limit for later in positive[i:])),'none_observed')
  for label2,population,field in [('inclusive_large_window_ns',prices[(label,clock,function)],'median_ns_per_call'),('inclusive_large_window_ratio',marginals[(label,clock,function)],'ratio')]:
   if len(population)!=len(instances)or {(r['copy'],r['arm'])for r in population}!=instances:raise ValueError('source-price population differs from request population')
   value=[Decimal(r[field])for r in population];row[label2+'_min']=min(value);row[label2+'_max']=max(value)
  rows.append(row)
 population=[r for r in rows if r['kind']=='function_clock'];totals={}
 for clock in sorted({r['clock']for r in population}):
  whole=[r for r in population if r['clock']==clock and r['complete']]
  for rank,row in enumerate(sorted(whole,key=lambda r:(-r['largest_count_ratio_max'],r['function'])),1):row['largest_count_ratio_rank_worst_first']=rank
  for percent in plan['threshold_percent']:
   total=sum(r['first_tested_count_all_later_at_most_'+str(percent)+'pct_overhead']!='none_observed'for r in whole);totals[clock,percent]=total;rows.append(dict(kind='threshold_count',clock=clock,threshold_percent=percent,value=total,complete_function_populations=len(whole)))
 counts=dict(distinct_functions=len({r['function']for r in population}),function_clock_populations=len(population),complete_function_clock_populations=sum(r['complete']for r in population),partial_function_clock_populations=sum(not r['complete']for r in population),complete_TSC_names=sum(r['complete']and r['clock']=='tsc'for r in population),complete_HPET_names=sum(r['complete']and r['clock']=='hpet'for r in population),request_ratio_cells=source_cells,source_snapshots=len(plan['labels']),new_KVM_boots=0,new_agent_credit_ns=0);rows.extend(dict(kind='count',metric=k,value=v)for k,v in counts.items())
 def totals_text(clock):return '/'.join(str(totals[clock,p])for p in plan['threshold_percent'])
 partial=', '.join(r['function']+' '+r['clock'].upper()+' ('+str(r['loaded_instances'])+' instances)'for r in population if not r['complete'])or'none'
 text=f'Request-cost grid across {counts["distinct_functions"]} controlled functions: {totals_text("tsc")} of {counts["complete_TSC_names"]} complete TSC populations reach at most 10%/25%/50% native overhead across all six loaded instances at a tested count and every later tested count; HPET counts are {totals_text("hpet")} of {counts["complete_HPET_names"]}. Earlier partial diagnostic populations: {partial}. CSV ranks complete populations per clock and retains one-call/16,384-call request ranges, inclusive marginal prices and first qualifying tested counts. Grid: 1/16/64/256/1,024/4,096/16,384 calls; no observed threshold means none on this grid. These are reported median ratios, not latency bounds or interpolated crossovers. Clocks, fixture recipes and source studies remain separate; recipe/loop/hash/test API costs remain included. Shared host, generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead remains unmeasured. Zero new KVM runs, admission or agent credit. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`, source `'+str(Path(plan['source_run']).relative_to(ROOT))+'/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
