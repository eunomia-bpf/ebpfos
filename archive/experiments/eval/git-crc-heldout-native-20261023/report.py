#!/usr/bin/env python3
"""Report inherited Git task-clock demand separately from parent HPET makespan."""
import argparse,collections,csv,gzip,io,itertools,json,statistics,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');arms=plan['arms'];pack_fixtures=record(raw/'pack-fixtures.json.gz')if(raw/'pack-fixtures.json.gz').exists()else{};rows=[];exact=timed=boundaries=completed=requests=0;permutations=list(itertools.permutations(range(4)));balanced=plan.get('balanced_subsets',False)
 for case in plan['cases']:
  fixture=record(raw/('fixture-'+case+'.json.gz'));rows.extend(dict(kind='fixture',case=case,metric=k,value=v)for k,v in fixture.items())
  for copy in [1,2]:
   guest=raw/f'{case}-{copy}'
   if not(guest/'control.rc.gz').exists():continue
   rc=int(gzip.decompress((guest/'control.rc.gz').read_bytes()));rows.append(dict(kind='guest',case=case,copy=copy,result=rc))
   if rc:continue
   if gzip.decompress((guest/'native-differential.rc.gz').read_bytes()).strip()!=b'0'or table(guest/'native-differential.csv.gz')!=[dict(cases='2624',errors='0')]:raise ValueError('native candidate differential failed')
   jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz');owners=table(guest/'owners.csv.gz');groups=collections.defaultdict(list);key=lambda r:tuple(r[k]for k in ['stage','workers','arm','block','replay','ordinal'])
   if len(jobs)!=11968 or len(batches)!=1924:raise ValueError('incomplete concurrent workload')
   if len(owners)!=32 or len({r['map_id']for r in owners})!=32 or {(int(r['worker']),r['arm'],int(r['cpu']))for r in owners}!={(w,a,w%8)for w in range(16)for a in arms[:2]}:raise ValueError('workers share mutable CRC state or placement differs')
   rows.extend(dict(kind='worker_owner',case=case,copy=copy,**r)for r in owners)
   for worker in range(16):
    checks=table(guest/f'checks-{worker}.csv.gz');transitions=table(guest/f'transitions-{worker}.csv.gz')
    if len(checks)!=120 or any(r['expected']!=r['result']or int(r['version'])!=(3 if r['phase']=='proposal'else 1)for r in checks):raise ValueError('CRC boundary mismatch')
    if[(r['phase'],r['operation'])for r in transitions]!=[('proposal',str(i))for i in range(3)]+[('restore',str(i))for i in [3,4]]:raise ValueError('publication/restore protocol differs')
    for phase in ['proposal','restore']:
     part=[r for r in transitions if r['phase']==phase]
     if any(int(r['result'])<0 or(phase=='restore'and int(r['result'])!=0)for r in part)or len({(r['crc'],r['calls'])for r in part})!=1:raise ValueError('component operation changed exercised state')
     if phase=='proposal'and(int(part[0]['calls'])!=40 or not int(part[0]['crc'])):raise ValueError('missing exercised state before publication')
    boundaries+=len(checks);rows.extend(dict(kind='manager_operation',case=case,copy=copy,worker=worker,**r)for r in transitions)
   for row in jobs:
    expected_fixture=pack_fixtures[row['pack']]
    if row['pack']!=plan['mix_slots'][(int(row['block'])+int(row['worker']))%4]:raise ValueError('mixed routing differs')
    if row['index_match']!='1'or row['hash']!=expected_fixture['expected_hash']or int(row['index_bytes'])!=expected_fixture['index_bytes']:raise ValueError('Git output mismatch')
    if int(row['compiled'])!=int(row['arm']in arms[:2])or int(row['version'])!=(3 if row['arm']=='selected'else 1):raise ValueError('wrong provider mode/version (native receipt version is adapter default1, candidate body is linked natively)')
    if any(int(row[k])<=0 for k in ['calls','bytes','commands']):raise ValueError('missing provider execution')
    groups[key(row)].append(row);requests+=int(row['commands'])*int(row['compiled'])
   for workers in plan['workers']:
    for arm in arms:
     for pack,info in pack_fixtures.items():
      part=[j for j in jobs if j['stage']=='timed'and int(j['workers'])==workers and j['arm']==arm and j['pack']==pack];rows.append(dict(kind='pack_workload',case=case,copy=copy,workers=workers,arm=arm,pack=pack,jobs=len(part),source_bytes_per_job=info['source_bytes'],packed_bytes_per_job=info['pack_bytes'],provider_requests=sum(int(j['commands'])for j in part),zlib_API_calls=sum(int(j['calls'])for j in part)))
   if len(groups)!=len(batches)or len({key(r)for r in batches})!=len(batches):raise ValueError('duplicate or missing batch')
   expected=[('warmup','16',arm,'0','0',str(i))for i,arm in enumerate(arms)]if balanced else[]
   for workers in plan['workers'][::1 if copy==1 else-1]:
    if not balanced:expected.extend(('warmup',str(workers),arm,'0','0',str(i))for i,arm in enumerate(arms))
    for block in range(24):
     base=list(permutations[block]);base=base[::-1]if copy==2 else base
     for replay in range(4):expected.extend(('timed',str(workers),arms[base[(i+replay)%4]],str(block),str(replay),str(i))for i in range(4))
   if[key(r)for r in batches]!=expected:raise ValueError('fanout/arm/replay order differs')
   subsets=collections.Counter()
   for batch in batches:
    workers=int(batch['workers']);part=groups[key(batch)]
    position=4*int(batch['block'])+int(batch['replay']);active={(position+slot)%16 for slot in range(workers)}
    if len(part)!=workers or {int(r['worker'])for r in part}!=active or int(batch['jobs'])!=workers or int(batch['batch_ns'])<=0:raise ValueError('batch population or timing differs')
    if batch['stage']=='timed':subsets[workers,batch['arm'],tuple(sorted(active))]+=1
   for(workers,arm,subset),count in sorted(subsets.items()):rows.append(dict(kind='active_subset',case=case,copy=copy,workers=workers,arm=arm,worker_set=','.join(map(str,subset)),batches=count,scope='16 cyclic caller windows six times per arm/fanout;caller CPU=caller%8;16 callers oversubscribe8 vCPUs'))
   if table(guest/'capacity.csv.gz')!=[dict(online_cpus='8',max_callers='16')]:raise ValueError('guest CPU/caller capacity differs')
   if table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
   counter=table(guest/'cpu-counter.csv.gz')
   if len(counter)!=1 or counter[0]['counter']!='PERF_COUNT_SW_TASK_CLOCK'or counter[0]['inherit']!='1'or counter[0]['sampling']!='0'or counter[0]['unit']!='ns':raise ValueError('child counter scope differs')
   for batch in batches:
    part=groups[key(batch)]
    if sum(int(r['task_clock_ns'])for r in part)!=int(batch['task_clock_ns']):raise ValueError('child task-clock sum differs')
   probe=table(guest/'cpu-inheritance-probe.csv.gz')
   if len(probe)!=1 or probe[0]['status']!='0':raise ValueError('counter inheritance probe incomplete')
   rows.append(dict(kind='cpu_inheritance_probe',case=case,copy=copy,**probe[0]))
   rows.append(dict(kind='counter_scope',case=case,copy=copy,scope=counter[0]['scope']))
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
    for arm in arms:
     values=[r for r in batches if r['stage']=='timed'and int(r['workers'])==workers and r['arm']==arm];cpu=[int(r['task_clock_ns'])for r in values];wall=[int(r['batch_ns'])for r in values]
     rows.append(dict(kind='cpu_price',case=case,copy=copy,workers=workers,arm=arm,batches=96,jobs=96*workers,mean_batch_ns=sum(cpu)/96,mean_ns_per_job=sum(cpu)/(96*workers),median_block_ns=statistics.median(cpu),paired_batch_ratio_median=statistics.median(c/w for c,w in zip(cpu,wall)),scope='summed Git/descendant task-clock;CPU per job is aggregate CPU/jobs;CPU per wall in paired-ratio column;controller CPU excluded'))
     for pack in pack_fixtures:
      part=[int(j['task_clock_ns'])for j in jobs if j['stage']=='timed'and int(j['workers'])==workers and j['arm']==arm and j['pack']==pack]
      rows.append(dict(kind='pack_cpu_price',case=case,copy=copy,workers=workers,arm=arm,pack=pack,jobs=len(part),mean_ns_per_job=sum(part)/len(part),scope='full Git job and descendant task-clock by input pack;not CRC call cost'))
    for arm in arms[:2]:
     for native in arms[2:]:
      measured={(r['arm'],int(r['block']),int(r['replay'])):int(r['task_clock_ns'])for r in batches if r['stage']=='timed'and int(r['workers'])==workers};left=[measured[arm,b,r]for b in range(24)for r in range(4)];right=[measured[native,b,r]for b in range(24)for r in range(4)];paired=[a/b for a,b in zip(left,right)]if all(right)else[]
      rows.append(dict(kind='cpu_native_comparison',case=case,copy=copy,workers=workers,arm=arm,native=native,matched=int((arm,native)in [('selected','native-candidate'),('original','native-original')]),ratio=sum(left)/sum(right)if sum(right)else'',paired_batch_ratio_median=statistics.median(paired)if paired else'',paired_batch_ratio_p95=sorted(paired)[math.ceil(.95*len(paired))-1]if paired else'',method='sum child task-clock;96 paired batches;zero denominators leave paired ratios unavailable'))
    original_cpu=sum(int(r['task_clock_ns'])for r in batches if r['stage']=='timed'and int(r['workers'])==workers and r['arm']=='original');selected_cpu=sum(int(r['task_clock_ns'])for r in batches if r['stage']=='timed'and int(r['workers'])==workers and r['arm']=='selected')
    rows.append(dict(kind='forced_cpu_gain',case=case,copy=copy,workers=workers,percent=100*(1-selected_cpu/original_cpu)if original_cpu else'',scope='forced retained proposal;no agent decision,savings or retention credit'))
    native_original_cpu=sum(int(r['task_clock_ns'])for r in batches if r['stage']=='timed'and int(r['workers'])==workers and r['arm']=='native-original');native_candidate_cpu=sum(int(r['task_clock_ns'])for r in batches if r['stage']=='timed'and int(r['workers'])==workers and r['arm']=='native-candidate')
    rows.append(dict(kind='native_cpu_gain',case=case,copy=copy,workers=workers,percent=100*(1-native_candidate_cpu/native_original_cpu)if native_original_cpu else'',scope='native candidate/original algorithm comparison;ratio of summed CPU;no agent credit'))
    for arm in arms[:2]:
     for native in arms[2:]:
      measured={(r['arm'],int(r['block']),int(r['replay'])):int(r['batch_ns'])for r in batches if r['stage']=='timed'and int(r['workers'])==workers};left=[measured[arm,b,r]for b in range(24)for r in range(4)];right=[measured[native,b,r]for b in range(24)for r in range(4)];paired=[a/b for a,b in zip(left,right)];p95=lambda v:sorted(v)[math.ceil(.95*len(v))-1];rows.append(dict(kind='native_comparison',case=case,copy=copy,workers=workers,arm=arm,native=native,matched=int((arm,native)in [('selected','native-candidate'),('original','native-original')]),ratio=means[workers,arm]/means[workers,native],extra_batch_ns=means[workers,arm]-means[workers,native],paired_batch_ratio_median=statistics.median(paired),paired_batch_ratio_p95=p95(paired),separate_p95_batch_ratio=p95(left)/p95(right),method='ratio of mean batch times;paired median/p95 and separate p95 ratios retained separately'))
    rows.append(dict(kind='forced_gain',case=case,copy=copy,workers=workers,percent=100*(1-means[workers,'selected']/means[workers,'original']),scope='fixed proposal forced for measurement; no new retention or agent-payback credit'))
    rows.append(dict(kind='native_wall_gain',case=case,copy=copy,workers=workers,percent=100*(1-means[workers,'native-candidate']/means[workers,'native-original']),scope='native candidate/original algorithm comparison;ratio of mean batch wall;no agent credit'))
   for workers in plan['workers']:
    for arm in arms:rows.append(dict(kind='scaling',case=case,copy=copy,workers=workers,arm=arm,throughput_vs_one_worker=workers*means[1,arm]/means[workers,arm],throughput_vs_eight_workers=(workers/8)*means[8,arm]/means[workers,arm],scope='within-guest aggregate jobs/second relative to the same arm at one worker; eight guest vCPUs;16 callers oversubscribe8 CPUs;additional private resident copies; shared host, no contention attribution'))
   completed+=1
 if(raw/'source-context.json.gz').exists():rows.append(dict(kind='compiler',metric='reused_source_key',value=record(raw/'source-context.json.gz')['compiler_identity']['source_key']))
 if(raw/'input-readback.json.gz').exists():rows.append(dict(kind='reused_inputs',**record(raw/'input-readback.json.gz')))
 for path in sorted(raw.glob('*-command.json.gz')):
  value=record(path)
  if'image_sha256'in value:rows.append(dict(kind='image',source=path.name,sha256=value['image_sha256']))
 for k in ['orders','scope','source_run','heldout_run','resident_run','selected_before_run_ns','task_clock','CPU_scope']:rows.append(dict(kind='protocol',metric=k,value=plan[k]))
 for metric,value in [('attempted_KVM_boots',state['KVM_boots']),('completed_KVM_boots',completed),('exact_Git_jobs',exact),('timed_Git_jobs',timed),('CRC_boundaries',boundaries),('compiled_provider_requests',requests),('complete',state['complete']),('native_differential_cases',completed*2624),('new_agent_decisions',0),('new_savings_credit_ns',0)]:rows.append(dict(kind='count',metric=metric,value=value))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 def span(kind,key,**filters):
  values=[float(r[key])for r in rows if r['kind']==kind and all(r.get(k)==v for k,v in filters.items())and r.get(key)not in ['',None]];return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 def gain_span(kind):
  values=[float(row['percent'])for row in rows if row['kind']==kind and row['workers']in[8,16]]
  return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 text=(f'Held-out Git index-pack, 32 objects/16 MiB: original compiled CRC costs {span("cpu_native_comparison","ratio",workers=8,arm="original",native="native-original")}x/{span("cpu_native_comparison","ratio",workers=16,arm="original",native="native-original")}x matched native CPU at 8/16 callers; the candidate costs {span("cpu_native_comparison","ratio",workers=8,arm="selected",native="native-candidate")}x/{span("cpu_native_comparison","ratio",workers=16,arm="selected",native="native-candidate")}x. Candidate CPU gains versus original are {gain_span("forced_cpu_gain")}% compiled and {gain_span("native_cpu_gain")}% native. These are ratios of summed CPU; paired medians/tails and wall comparisons remain separate. {completed} sequential eight-vCPU KVM guests check {exact:,} Git outputs, {boundaries:,} CRC boundaries and {completed*2624:,} native differential cases. Both algorithms use identical provider source for their compiled/native pair; seven retained inputs, eleven application files and the live-agent held-out pack are unchanged. CSV covers 1/2/4/8/16 callers, 24 balanced blocks and four replays. Complete process/provider/test-API costs include inherited child task-clock, which can include host descheduling; controller CPU is excluded. HPET wall includes fork/exec/release/wait/counter setup; checking follows timing. Replacements occur outside job timers; no new agent decision or savings credit. Sixteen callers share eight CPUs. Generic verifier extensions/cap 2,048 versus upstream 256 remain; isolated CRC-call and whole compiled-kernel costs are unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n')
 if not state['complete']:text='Incomplete held-out workload: '+state.get('error',state['phase'])+'. '+text
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
