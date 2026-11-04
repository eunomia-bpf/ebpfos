#!/usr/bin/env python3
"""Read concurrent Git makespan, native comparisons and actual provider work."""
import argparse,collections,csv,gzip,io,itertools,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');arms=plan['arms'];rows=[];exact=timed=boundaries=completed=requests=0;permutations=list(itertools.permutations(range(4)));balanced=plan.get('balanced_subsets',False)
 for case in plan['cases']:
  fixture=record(raw/('fixture-'+case+'.json.gz'));rows.extend(dict(kind='fixture',case=case,metric=k,value=v)for k,v in fixture.items())
  for copy in [1,2]:
   guest=raw/f'{case}-{copy}'
   if not(guest/'control.rc.gz').exists():continue
   rc=int(gzip.decompress((guest/'control.rc.gz').read_bytes()));rows.append(dict(kind='guest',case=case,copy=copy,result=rc))
   if rc:continue
   jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz');owners=table(guest/'owners.csv.gz');groups=collections.defaultdict(list);key=lambda r:tuple(r[k]for k in ['stage','workers','arm','block','replay','ordinal'])
   if len(jobs)!=(2704 if balanced else 2716)or len(batches)!=(1156 if balanced else 1164):raise ValueError('incomplete concurrent workload')
   if len(owners)!=8 or len({r['map_id']for r in owners})!=8 or {(int(r['worker']),r['arm'],int(r['cpu']))for r in owners}!={(w,a,w)for w in range(4)for a in arms[:2]}:raise ValueError('workers share mutable CRC state or placement differs')
   rows.extend(dict(kind='worker_owner',case=case,copy=copy,**r)for r in owners)
   for worker in range(4):
    checks=table(guest/f'checks-{worker}.csv.gz');transitions=table(guest/f'transitions-{worker}.csv.gz')
    if len(checks)!=120 or any(r['expected']!=r['result']or int(r['version'])!=(3 if r['phase']=='proposal'else 1)for r in checks):raise ValueError('CRC boundary mismatch')
    if[(r['phase'],r['operation'])for r in transitions]!=[('proposal',str(i))for i in range(3)]+[('restore',str(i))for i in [3,4]]:raise ValueError('publication/restore protocol differs')
    for phase in ['proposal','restore']:
     part=[r for r in transitions if r['phase']==phase]
     if any(int(r['result'])<0 or(phase=='restore'and int(r['result'])!=0)for r in part)or len({(r['crc'],r['calls'])for r in part})!=1:raise ValueError('component operation changed exercised state')
     if phase=='proposal'and(int(part[0]['calls'])!=40 or not int(part[0]['crc'])):raise ValueError('missing exercised state before publication')
    boundaries+=len(checks);rows.extend(dict(kind='manager_operation',case=case,copy=copy,worker=worker,**r)for r in transitions)
   for row in jobs:
    if row['index_match']!='1'or row['hash']!=fixture['expected_hash']or int(row['index_bytes'])!=fixture['index_bytes']:raise ValueError('Git output mismatch')
    if int(row['compiled'])!=int(row['arm']in arms[:2])or int(row['version'])!=(3 if row['arm']=='selected'else 1):raise ValueError('wrong provider mode/version')
    if row['arm']!='native-zlib'and any(int(row[k])<=0 for k in ['calls','bytes','commands']):raise ValueError('missing provider execution')
    groups[key(row)].append(row);requests+=int(row['commands'])*int(row['compiled'])
   if len(groups)!=len(batches)or len({key(r)for r in batches})!=len(batches):raise ValueError('duplicate or missing batch')
   expected=[('warmup','4',arm,'0','0',str(i))for i,arm in enumerate(arms)]if balanced else[]
   for workers in plan['workers'][::1 if copy==1 else-1]:
    if not balanced:expected.extend(('warmup',str(workers),arm,'0','0',str(i))for i,arm in enumerate(arms))
    for block in range(24):
     base=list(permutations[block]);base=base[::-1]if copy==2 else base
     for replay in range(4):expected.extend(('timed',str(workers),arms[base[(i+replay)%4]],str(block),str(replay),str(i))for i in range(4))
   if[key(r)for r in batches]!=expected:raise ValueError('fanout/arm/replay order differs')
   subsets=collections.Counter()
   for batch in batches:
    workers=int(batch['workers']);part=groups[key(batch)]
    active=set(range(workers));position=int(batch['block'])+int(batch['replay'])
    if balanced and workers==1:active={position%4}
    if balanced and workers==2:active=set(list(itertools.combinations(range(4),2))[position%6])
    if len(part)!=workers or {int(r['worker'])for r in part}!=active or int(batch['jobs'])!=workers or int(batch['batch_ns'])<=0:raise ValueError('batch population or timing differs')
    if batch['stage']=='timed':subsets[workers,batch['arm'],tuple(sorted(active))]+=1
   for(workers,arm,subset),count in sorted(subsets.items()):rows.append(dict(kind='active_subset',case=case,copy=copy,workers=workers,arm=arm,worker_set=','.join(map(str,subset)),batches=count,scope='actual resident copies and pinned guest CPUs; all4 singletons/all6 pairs balanced in the corrected schedule'))
   if table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
   exact+=len(jobs);timed+=sum(r['stage']=='timed'for r in jobs);means={}
   for workers in plan['workers']:
    for arm in arms:
     measured=[r for r in batches if r['stage']=='timed'and int(r['workers'])==workers and r['arm']==arm];blocks=[]
     for block in range(24):
      values=[int(r['batch_ns'])for r in measured if int(r['block'])==block]
      if len(values)!=4:raise ValueError('missing replay')
      value=sum(values)/4;blocks.append(value);rows.append(dict(kind='block_price',case=case,copy=copy,workers=workers,arm=arm,block=block,mean_batch_ns=value,jobs=4*workers))
     mean=sum(blocks)/24;means[workers,arm]=mean;q=statistics.quantiles(blocks,n=4,method='inclusive');rows.append(dict(kind='price',case=case,copy=copy,workers=workers,arm=arm,batches=96,jobs=96*workers,mean_batch_ns=mean,mean_ns_per_job=mean/workers,jobs_per_second=workers*1e9/mean,median_block_ns=statistics.median(blocks),q25_ns=q[0],q75_ns=q[2],scope='end-to-end concurrent batch makespan includes fork/exec, release and wait; exact-output checking outside timer; warm pack; private compiled owner per worker'))
     part=[r for r in jobs if r['stage']=='timed'and int(r['workers'])==workers and r['arm']==arm];rows.append(dict(kind='execution_work',case=case,copy=copy,workers=workers,arm=arm,jobs=len(part),zlib_API_calls=sum(int(r['calls'])for r in part),provider_requests=sum(int(r['commands'])for r in part),provider_bytes=sum(int(r['bytes'])for r in part),scope='actual receipts; default zlib uninstrumented; workload scale, not an isolated per-call cost'))
    for arm in arms[:2]:
     for native in arms[2:]:rows.append(dict(kind='native_comparison',case=case,copy=copy,workers=workers,arm=arm,native=native,ratio=means[workers,arm]/means[workers,native],extra_batch_ns=means[workers,arm]-means[workers,native]))
    rows.append(dict(kind='forced_gain',case=case,copy=copy,workers=workers,percent=100*(1-means[workers,'selected']/means[workers,'original']),scope='fixed proposal forced for measurement; no new retention or agent-payback credit'))
   for workers in plan['workers']:
    for arm in arms:rows.append(dict(kind='scaling',case=case,copy=copy,workers=workers,arm=arm,throughput_vs_one_worker=workers*means[1,arm]/means[workers,arm],scope='within-guest aggregate jobs/second relative to the same arm at one worker; additional resident copies and four guest vCPUs; shared host, no contention attribution'))
   completed+=1
 if(raw/'source-context.json.gz').exists():rows.append(dict(kind='compiler',metric='reused_source_key',value=record(raw/'source-context.json.gz')['compiler_identity']['source_key']))
 if(raw/'input-readback.json.gz').exists():rows.append(dict(kind='reused_inputs',**record(raw/'input-readback.json.gz')))
 for path in sorted(raw.glob('*-command.json.gz')):
  value=record(path)
  if'image_sha256'in value:rows.append(dict(kind='image',source=path.name,sha256=value['image_sha256']))
 for k in ['orders','scope','source_run','fixtures','resident_run','selected_before_run_ns']:rows.append(dict(kind='protocol',metric=k,value=plan[k]))
 for metric,value in [('attempted_KVM_boots',state['KVM_boots']),('completed_KVM_boots',completed),('exact_Git_jobs',exact),('timed_Git_jobs',timed),('CRC_boundaries',boundaries),('compiled_provider_requests',requests),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 outcomes=[]
 for case in plan['cases']:
  ratios=[float(r['ratio'])for r in rows if r['kind']=='native_comparison'and r['case']==case and r['workers']==4 and r['arm']=='original'and r['native']=='native-source'];scale=[r['throughput_vs_one_worker']for r in rows if r['kind']=='scaling'and r['case']==case and r['workers']==4 and r['arm']=='original']
  if ratios:outcomes.append(f'{case}: original four-worker batch time {min(ratios):.3f}–{max(ratios):.3f}x native-source, throughput {min(scale):.2f}–{max(scale):.2f}x its one-worker rate')
 result='; '.join(outcomes)if outcomes else'no completed concurrency price; '+state.get('error',state['phase'])
 prior_boots=0
 if(raw/'prior-concurrent.csv.gz').exists():
  prior=table(raw/'prior-concurrent.csv.gz');prior_boots=int(next(r['value']for r in prior if r['kind']=='count'and r['metric']=='attempted_KVM_boots'));rows.extend(dict(r,kind='prior_'+r['kind'],prior_source=plan['prior_run'])for r in prior);rows.append(dict(kind='count',metric='all_protocol_KVM_boots',value=state['KVM_boots']+prior_boots))
 method='All4 singleton workers/all6 worker pairs are balanced; 'if balanced else'Initial fixed-prefix worker schedule; '
 text=f'Unmodified Git index-pack at 1/2/4 concurrent jobs, with private linked CRC state per compiled worker: {result}. {completed}/{state["KVM_boots"]} new completed/attempted KVM guests, {exact:,} exact pack/index checks, {boundaries} CRC boundaries and {requests:,} compiled provider requests. '+method+f'four arms rotate all24 orders with four replays; allocation/fanout/case orders reverse in copy2. Batch makespan includes fork/exec/dispatch; checking stays outside its timer. Existing proposal/compiled bytes; no new agent decision, payback credit or isolated bottleneck/whole-kernel claim. Shared host, four guest vCPUs, HPET; generic extensions/cap2,048 versus upstream256. '+(f'{prior_boots} earlier fixed-prefix guests remain marked in CSV. 'if prior_boots else'')+f'[CSV](results.csv); raw `{raw.relative_to(ROOT)}/`'+(f'; prior `{Path(plan["prior_run"]).relative_to(ROOT)}/`'if prior_boots else'')+'.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
