#!/usr/bin/env python3
"""Report observed grid thresholds without treating sampled medians as bounds."""
import argparse,collections,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));source=list(csv.DictReader(gzip.open(raw/'source.csv.gz','rt')));functions=collections.defaultdict(list)
 for entry in source:
  if entry['kind']=='request_native_comparison':functions[entry['function']].append(entry)
 if len(functions)!=22:raise ValueError('expected the complete22-function cohort')
 rows=[];counts=[1,16,64,256,1024,4096,16384];thresholds=[('10',1.10),('25',1.25),('50',1.50)]
 for function,data in sorted(functions.items()):
  groups=collections.defaultdict(list)
  for r in data:groups[int(r['count'])].append(r)
  if set(groups)!={0,*counts}or any(len(group)!=6 or len({(r['copy'],r['arm'])for r in group})!=6 for group in groups.values()):raise ValueError('missing or duplicated loaded instance')
  maxima={count:max(float(r['ratio'])for r in groups[count])for count in counts}
  row=dict(function=function,loaded_instances=6,source_run=plan['source_run'],new_KVM_boots=0,largest_tested_count=16384,one_call_ratio_min=min(float(r['ratio'])for r in groups[1]),one_call_ratio_max=maxima[1],largest_count_ratio_min=min(float(r['ratio'])for r in groups[16384]),largest_count_ratio_max=maxima[16384])
  for label,threshold in thresholds:row['first_tested_count_with_all_later_reported_ratios_le_'+label+'pct_overhead']=next((count for index,count in enumerate(counts)if all(maxima[c]<=threshold for c in counts[index:])),'none_observed')
  prices=[float(r['median_ns_per_call'])for r in source if r['kind']=='incremental_price'and r['function']==function and r['arm']!='native'];ratios=[float(r['ratio'])for r in source if r['kind']=='incremental_native_comparison'and r['function']==function]
  if len(prices)!=6 or len(ratios)!=6:raise ValueError('missing large-window source prices')
  row.update(inclusive_large_window_ns_min=min(prices),inclusive_large_window_ns_max=max(prices),inclusive_large_window_ratio_min=min(ratios),inclusive_large_window_ratio_max=max(ratios));rows.append(row)
 totals={label:sum(r['first_tested_count_with_all_later_reported_ratios_le_'+label+'pct_overhead']!='none_observed'for r in rows)for label,_ in thresholds};qualifying=[r for r in rows if r['first_tested_count_with_all_later_reported_ratios_le_10pct_overhead']!='none_observed'];names=', '.join(r['function']+' at '+str(r['first_tested_count_with_all_later_reported_ratios_le_10pct_overhead'])for r in qualifying)
 text=f'The prior 22-function TSC cohort has {totals["10"]}/22 functions with a tested batching threshold at which all six loaded-instance full-request ratios, and all later tested counts, have at most 10% overhead against native; thresholds of at most 25% and 50% overhead exist for {totals["25"]}/22 and {totals["50"]}/22. '+('The 10% cases are '+names+'. 'if names else'')+'Counts are 1/16/64/256/1,024/4,096/16,384; absent thresholds mean none was observed on this grid. CSV retains one-call and largest-count ranges plus inclusive large-window source prices. This is a derivation of reported medians, not a bound on requests or an interpolated crossover. Fixed test-API cost can amortize while compiler-generated call/recipe cost remains. Prices include fixture entry, preparation, looping, hashing and API variance. Shared-host source study, eligible TSC, generic verifier extensions/cap 2,048 versus upstream 256; controlled 22/279 and U traced 229/279 remain separate. Zero new KVM runs, coverage or agent credit. [CSV](results.csv); source `'+str(Path(plan['source_run']).relative_to(ROOT))+'/`, derivation raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
