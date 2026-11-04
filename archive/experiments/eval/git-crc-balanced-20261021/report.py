#!/usr/bin/env python3
"""Read balanced Git workload timings and retain both native baselines."""
import argparse,collections,csv,gzip,io,itertools,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');arms=plan['arms'];rows=[];checked=timed=boundaries=completed=0;outcomes=[];permutations=list(itertools.permutations(range(4)))
 fixture=record(raw/'fixture.json.gz')if(raw/'fixture.json.gz').exists()else{}
 if plan.get('case','uniform')!='uniform':rows.extend(dict(kind='fixture',metric=key,value=value)for key,value in fixture.items())
 for copy in [1,2]:
  guest=raw/f'copy-{copy}'
  if not(guest/'control.rc.gz').exists():continue
  rc=int(gzip.decompress((guest/'control.rc.gz').read_bytes()));rows.append(dict(kind='guest',copy=copy,result=rc))
  if rc:continue
  jobs=table(guest/'jobs.csv.gz');checks=table(guest/'checks.csv.gz');checked+=len(jobs);boundaries+=len(checks)
  if len(jobs)!=1540 or len(checks)!=120:raise ValueError('incomplete Git or CRC population')
  if any(r['expected']!=r['result']for r in checks):raise ValueError('CRC boundary mismatch')
  for r in jobs:
   if r['index_match']!='1'or r['hash']!=fixture['expected_hash']or int(r['index_bytes'])!=fixture['index_bytes']:raise ValueError('Git output mismatch')
   if r['compiled']!=str(int(r['arm']in ['original','selected']))or int(r['version'])!=(3 if r['arm']=='selected'else 1):raise ValueError('provider mode/version differs')
   if r['arm']!='native-zlib'and any(int(r[k])<=0 for k in ['calls','bytes','commands']):raise ValueError('missing CRC execution receipt')
  warmup=[r for r in jobs if r['stage']=='warmup'];measured=[r for r in jobs if r['stage']=='timed'];timed+=len(measured)
  if len(warmup)!=4 or {r['arm']for r in warmup}!=set(arms)or len(measured)!=1536:raise ValueError('warmup/timing population differs')
  groups=collections.defaultdict(list)
  for r in measured:groups[int(r['block']),int(r['replay'])].append(r)
  if set(groups)!=set(itertools.product(range(48),range(8))):raise ValueError('missing timing blocks')
  bases=collections.Counter();values={arm:[]for arm in arms}
  for block in range(48):
   base=list(permutations[block%24]);base=base[::-1]if copy==2 else base;bases[tuple(base)]+=1
   for replay in range(8):
    ordered=sorted(groups[block,replay],key=lambda r:int(r['ordinal']))
    if[int(r['ordinal'])for r in ordered]!=list(range(4))or[r['arm']for r in ordered]!=[arms[base[(ordinal+replay)%4]]for ordinal in range(4)]:raise ValueError('arm order differs')
   for arm in arms:
    ns=sum(int(r['job_ns'])for r in measured if int(r['block'])==block and r['arm']==arm)/8;values[arm].append(ns);rows.append(dict(kind='block_price',copy=copy,arm=arm,block=block,mean_job_ns=ns,jobs=8))
  if len(bases)!=24 or set(bases.values())!={2}:raise ValueError('base arm permutations unbalanced')
  if table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
  transitions=table(guest/'transitions.csv.gz');publication=[r for r in transitions if r['phase']=='proposal'];restored=[r for r in transitions if r['phase']=='restore']
  if[r['operation']for r in publication]!=['0','1','2']or len({(r['crc'],r['calls'])for r in publication})!=1 or int(publication[0]['calls'])!=40 or int(publication[0]['crc'])==0:raise ValueError('exercised state did not survive publication')
  if[r['operation']for r in restored]!=['3','4']or len({(r['crc'],r['calls'])for r in restored})!=1:raise ValueError('restore changed state')
  rows.extend(dict(r,kind='manager_operation',copy=copy)for r in transitions)
  means={arm:sum(values[arm])/48 for arm in arms}
  for arm in arms:
   q=statistics.quantiles(values[arm],n=4,method='inclusive');rows.append(dict(kind='call_price',copy=copy,arm=arm,jobs=384,mean_job_ns=means[arm],median_block_ns=statistics.median(values[arm]),q25_ns=q[0],q75_ns=q[2],scope=('end-to-end fork/exec Git index-pack job; fixed warmed2MiB pack; output checking outside job timer;48 balanced8-job blocks'if plan.get('case','uniform')=='uniform'else'end-to-end fork/exec Git index-pack job; fixed warmed Linux-source excerpt pack; actual packed/uncompressed sizes in fixture rows; output checking outside job timer;48 balanced8-job blocks')))
  for native in ['native-source','native-zlib']:
   for arm in ['original','selected']:rows.append(dict(kind='native_comparison',copy=copy,arm=arm,native=native,ratio=means[arm]/means[native],extra_ns=means[arm]-means[native],median_paired_block_ratio=statistics.median(a/b for a,b in zip(values[arm],values[native]))))
  item=dict(kind='gain',copy=copy,percent=100*(1-means['selected']/means['original']),paired_median_percent=statistics.median(100*(1-b/a)for a,b in zip(values['original'],values['selected'])),wins=sum(b<a for a,b in zip(values['original'],values['selected'])),blocks=48,scope='fixed previously qualified candidate; measurement only, no new keep/retire decision or agent-payback credit');rows.append(item);outcomes.append(item);completed+=1
 if(raw/'source-context.json.gz').exists():rows.append(dict(kind='compiler',metric='borrowed_source_key',value=record(raw/'source-context.json.gz')['compiler_identity']['source_key']))
 if(raw/'input-readback.json.gz').exists():rows.append(dict(kind='reused_inputs',**record(raw/'input-readback.json.gz')))
 for metric,value in [('attempted_KVM_boots',state['KVM_boots']),('completed_KVM_boots',completed),('exact_Git_jobs',checked),('timed_Git_jobs',timed),('CRC_boundaries',boundaries),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 if outcomes:
  ratios={native:[float(r['ratio'])for r in rows if r['kind']=='native_comparison'and r['arm']=='selected'and r['native']==native]for native in ['native-source','native-zlib']};gains=[r['percent']for r in outcomes]
  result=f'replacement job time is {min(ratios["native-source"]):.3f}–{max(ratios["native-source"]):.3f}x native-source and {min(ratios["native-zlib"]):.3f}–{max(ratios["native-zlib"]):.3f}x native-zlib; {min(gains):+.2f}–{max(gains):+.2f}% less time than the original compiled CRC'
 else:result='no completed balanced price; '+state.get('error',state['phase'])
 method='Four arms rotate every job through all 24 permutations twice per guest, with eight replays per block; allocation and base orders reverse in copy two. Existing compiled bytes and public zlib adapter are reused; publication preserves exercised CRC/call fields.'if completed else'Planned protocol: four arms, all 24 permutations twice per guest, eight replays per block, reversed allocation/base orders in copy two; existing compiled bytes and public zlib adapter, with CRC/call-field preservation checks.'
 fixture_label='uniform 2MiB pack'if plan.get('case','uniform')=='uniform'else f'Linux-source excerpt pack ({fixture["source_bytes"]:,} uncompressed bytes, {fixture["pack_bytes"]:,} packed bytes)'
 text=f'Balanced unmodified Git index-pack on the fixed warmed {fixture_label}: {result}. {completed} completed KVM guests ({state["KVM_boots"]} attempted), {checked:,} exact pack/full-index matches ({timed:,} timed jobs) and {boundaries} CRC boundaries. {method} Costs include fork/exec, Git, adapter work and test-API dispatch; this fixture adds no agent decision, payback credit or whole-kernel performance claim. Shared host, canonical generic verifier extensions and subprogram cap 2,048 versus upstream 256; budgets unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
