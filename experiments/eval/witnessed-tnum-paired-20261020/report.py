#!/usr/bin/env python3
"""Report interleaved snapshot differences without calling them isolated binding costs."""
import argparse,collections,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];ARMS=['native','older','older-copy','latest']
def records(path):
 with gzip.open(path,'rt')as f:return list(csv.DictReader(f))
def report(raw,report_dir=None,write_raw=True):
 destination=Path(report_dir)if report_dir else HERE;plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));timing='job_ns'if plan.get('measurement')=='outer-only'else'inner_sum_ns';counts=plan['counts'];replays=int(plan['replays']);chunks=replays//int(plan['chunk_requests']);low,high=counts[-2:];rows=[];summaries={};comparisons=[];requests=boundaries=0
 for copy in [1,2]:
  guest=raw/('copy-'+str(copy));data=records(guest/'cases.csv.gz');population={(r['arm'],int(r['block']),int(r['count'])):r for r in data}
  if len(population)!=4*48*4 or len(data)!=len(population):raise ValueError('incomplete or duplicate timing population')
  for block in range(48):
   for count in counts:
    group=[population[(a,block,count)]for a in ARMS]
    if len({(r['seed'],r['result'],r['replays'])for r in group})!=1 or int(group[0]['replays'])!=replays:raise ValueError('inputs or results differ across arms')
  summary=records(guest/'results.csv.gz')[0]
  if int(summary['requests'])!=len(data)*replays:raise ValueError('request count differs')
  requests+=int(summary['requests']);checks=records(guest/'correctness.csv.gz')
  if len(checks)!=512 or any(r['result']!=r['expected']for r in checks):raise ValueError('boundary mismatch')
  boundaries+=len(checks)
  clock=records(guest/'clock.csv.gz')
  plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()))
  if len(clock)!=1 or not clock[0]['start']or clock[0]['start']!=clock[0]['end']or(plan.get('clock_selection')!='kernel-default'and clock[0]['start']!='hpet'):raise ValueError('clock changed')
  if(guest/'clock-context.csv.gz').exists():rows.extend(dict(r,kind='clock_context',copy=copy)for r in records(guest/'clock-context.csv.gz'))
  admission=records(guest/'admission.csv.gz')
  if len(admission)!=3 or any(r['status']!='admitted'for r in admission):raise ValueError('not all compiled arms admitted')
  rows.extend(dict(r,kind='admission',copy=copy)for r in admission)
  groups=collections.defaultdict(list)
  for r in records(guest/'orders.csv.gz'):groups[(int(r['block']),int(r['count']),int(r['chunk']))].append((int(r['ordinal']),r['arm']))
  if len(groups)!=48*4*chunks:raise ValueError('missing request chunks')
  bases={};coverage=collections.Counter()
  for (block,count,chunk),order in groups.items():
   ordered=[a for _,a in sorted(order)]
   if len(order)!=4 or {n for n,_ in order}!=set(range(4))or set(ordered)!=set(ARMS):raise ValueError('bad arm order')
   if count==0 and chunk==0:bases[block]=ordered;coverage[tuple(ordered)]+=1
  if len(coverage)!=24 or set(coverage.values())!={2}:raise ValueError('arm permutations unbalanced')
  for (block,count,chunk),order in groups.items():
   ordered=[a for _,a in sorted(order)];base=bases[block]
   if ordered!=base[chunk%4:]+base[:chunk%4]:raise ValueError('chunk rotation differs')
  rows.extend(dict(kind='order_coverage',copy=copy,order='/'.join(k),value=v,scope='48 blocks, each base permutation twice; all counts use the same cyclic chunk rotations')for k,v in sorted(coverage.items()))
  marginal={}
  for arm in ARMS:
   marginal[arm]=[(int(population[(arm,b,high)][timing])-int(population[(arm,b,low)][timing]))/replays/(high-low) for b in range(48)]
   med=statistics.median(marginal[arm]);q=statistics.quantiles(marginal[arm],n=4,method='inclusive');zero=statistics.median(int(population[(arm,b,0)][timing])/replays for b in range(48));summaries[(copy,arm)]=med
   rows.append(dict(kind='call_price',copy=copy,arm=arm,ns_per_call=med,q25=q[0],q75=q[2],zero_bracket_ns=zero,blocks=48,scope=f'paired {high}-minus-{low}-call windows, each averaged over{replays} requests; source plus valid input recipe,loop and sum; negative block differences retained'+('; outer burst timing includes test-API/control variance'if timing=='job_ns'else'')))
   for b,value in enumerate(marginal[arm]):rows.append(dict(kind='block_price',copy=copy,arm=arm,block=b,ns_per_call=value))
   for count in counts:rows.append(dict(kind='inclusive_window',copy=copy,arm=arm,count=count,inner_ns=statistics.median(int(population[(arm,b,count)][timing])/replays for b in range(48)),job_ns=statistics.median(int(population[(arm,b,count)]['job_ns'])/replays for b in range(48))))
  for arm in ['older-copy','latest']:
   deltas=[a-b for a,b in zip(marginal[arm],marginal['older'])];q=statistics.quantiles(deltas,n=4,method='inclusive');item=dict(kind='paired_difference',copy=copy,arm=arm,relative_to='older',ns_per_call=statistics.median(deltas),q25=q[0],q75=q[2],positive_blocks=sum(v>0 for v in deltas),blocks=48,ratio=summaries[(copy,arm)]/summaries[(copy,'older')]if summaries[(copy,'older')]>0 else'');rows.append(item);comparisons.append(item)
 calls=json.loads(gzip.decompress((raw/'calls.json.gz').read_bytes()))
 if len(calls)!=6 or any(not r['source_calls']for r in calls):raise ValueError('source call readback incomplete')
 rows.extend(dict(r,kind='stock_jit_call')for r in calls)
 for label in ['older','latest']:
  context=json.loads(gzip.decompress((raw/(label+'-context.json.gz')).read_bytes()));rows.append(dict(kind='compiler',arm=label,metric='source_key',value=context['compiler_identity']['source_key'],scope='borrowed objects; no recompilation or compiler-source change'))
 code=json.loads(gzip.decompress((raw/'prior-code-readback.json.gz').read_bytes()));rows.extend(dict(r,kind='code_comparison')for r in code['sections'])
 for metric,value in [('KVM_boots',2),('timed_requests',requests),('boundary_checks',boundaries),('witnessed_priced_names',18),('witnessed_denominator',279),('maximum_calls',high),('copies',2),('blocks_per_copy',48),('replays',replays),('subprogram_cap',2048),('upstream_subprogram_cap',256),('instruction_limit',1000000)]:rows.append(dict(kind='count',metric=metric,value=value))
 if plan.get('function'):rows=[r for r in rows if not(r['kind']=='count'and r['metric']=='witnessed_priced_names')]
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 body=next(r for r in code['sections']if r['part']=='body');caller=next(r for r in code['sections']if r['part']=='caller')
 code_text=f"Source BPF slots {body['old_slots']}/{body['new_slots']} ({'identical bytes'if body['bytes_equal']else'different bytes'}); caller slots {caller['old_slots']}/{caller['new_slots']}."
 span=lambda arm:(min(summaries[(c,arm)]for c in [1,2]),max(summaries[(c,arm)]for c in [1,2]));latest=span('latest');older=span('older');native=span('native');delta=[r['ns_per_call']for r in comparisons if r['arm']=='latest'];duplicate=[r['ns_per_call']for r in comparisons if r['arm']=='older-copy'];wins=[r['positive_blocks']for r in comparisons if r['arm']=='latest']
 ratios=[r['ratio']for r in comparisons if r['arm']=='latest'];controls=[r for r in comparisons if r['arm']=='older-copy']
 direction='changes direction'if (ratios[0]-1)*(ratios[1]-1)<0 else 'has matching signs'
 text=(f'Interleaved tnum_step snapshot timing {direction}: latest/earlier median ratios {ratios[0]:.3f}x and {ratios[1]:.3f}x. Latest costs {latest[0]:.3f}–{latest[1]:.3f}ns, earlier {older[0]:.3f}–{older[1]:.3f}ns, native {native[0]:.3f}–{native[1]:.3f}ns per call. Identical-copy control medians differ by {min(duplicate):.3f}–{max(duplicate):.3f}ns, but IQR bounds span {min(r["q25"]for r in controls):.3f} to {max(r["q75"]for r in controls):.3f}ns; a stable timing change remains unresolved. Two KVM guests check {requests:,} requests/{boundaries:,} boundaries, balance all 24 orders and switch arms every 64 requests; six stock-JIT source calls remain. {code_text} Prices use 64−16-call windows and include recipe/loop/sum. Coverage stays 18/279; larger windows remain refused. No application benefit inferred. Generic extensions/cap 2048 versus upstream 256; budget unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n')
 if plan.get('function'):
  compiled=[summaries[(c,a)]for c in [1,2]for a in ARMS[1:]]
  text=(f'Interleaved {plan["function"]}: three identical independently loaded compiled callers cost {min(compiled):.3f}–{max(compiled):.3f}ns versus {native[0]:.3f}–{native[1]:.3f}ns native per call in two KVM guests. All {requests:,} requests/{boundaries:,} boundaries match; six stock-JIT source calls remain. {code_text} Paired{high}−{low}-call estimates include argument preparation,output handling,loop and varying test-API/control work; shared-host effects remain. Generic extensions/cap2048 versus upstream256,budget unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 if write_raw:
  for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
