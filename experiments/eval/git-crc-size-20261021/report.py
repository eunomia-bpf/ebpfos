#!/usr/bin/env python3
"""Read the workload-size curve without assigning end-to-end time to one call."""
import argparse,collections,csv,gzip,io,itertools,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[];completed=exact=timed=boundaries=requests=0;arms=plan['arms'];fixtures=record(raw/'fixtures.json.gz')if(raw/'fixtures.json.gz').exists()else[]
 for item in fixtures:rows.append(dict(kind='fixture',**item))
 means={}
 for copy in [1,2]:
  guest=raw/f'copy-{copy}'
  if not(guest/'control.rc.gz').exists():continue
  rc=int(gzip.decompress((guest/'control.rc.gz').read_bytes()));rows.append(dict(kind='guest',copy=copy,value=rc))
  if rc:continue
  jobs=table(guest/'jobs.csv.gz');checks=table(guest/'checks.csv.gz');transitions=table(guest/'transitions.csv.gz')
  if len(checks)!=120 or any(r['expected']!=r['result']or int(r['version'])!=(3 if r['phase']=='proposal'else 1)for r in checks):raise ValueError('CRC boundary mismatch')
  if[(r['phase'],int(r['operation']))for r in transitions]!=[('proposal',i)for i in range(3)]+[('restore',i)for i in [3,4]]:raise ValueError('publication/restore differs')
  for phase in ['proposal','restore']:
   part=[r for r in transitions if r['phase']==phase]
   if any(int(r['result'])<0 or(phase=='restore'and int(r['result'])!=0)for r in part)or len({(r['crc'],r['calls'])for r in part})!=1:raise ValueError('component transition changed CRC state')
   if phase=='proposal'and(int(part[0]['calls'])!=40 or not int(part[0]['crc'])):raise ValueError('missing exercised state before publication')
  rows.extend(dict(kind='manager_operation',copy=copy,**r)for r in transitions);boundaries+=len(checks)
  if table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
  order_fixtures=fixtures[::1 if copy==1 else-1];expected=[]
  for fixture in order_fixtures:
   label=fixture['fixture'];expected.extend((label,'warmup',arms[i if copy==1 else 3-i],'0','0',str(i))for i in range(4))
   for block,permutation in enumerate(itertools.permutations(range(4))):
    order=permutation[::1 if copy==1 else-1]
    for replay in range(4):expected.extend((label,'timed',arms[order[(i+replay)%4]],str(block),str(replay),str(i))for i in range(4))
  if[tuple(r[k]for k in ['fixture','stage','arm','block','replay','ordinal'])for r in jobs]!=expected:raise ValueError('fixture/arm/replay schedule differs')
  lookup={f['fixture']:f for f in fixtures}
  for r in jobs:
   f=lookup[r['fixture']];compiled=r['arm']in arms[:2];version=3 if r['arm']=='selected'else 1
   if r['hash']!=f['expected_hash']or int(r['index_bytes'])!=f['index_bytes']or r['index_match']!='1':raise ValueError('Git output mismatch')
   if int(r['compiled'])!=int(compiled)or int(r['version'])!=version or int(r['job_ns'])<=0:raise ValueError('provider/timer differs')
   if r['arm']!='native-zlib'and any(int(r[k])<=0 for k in ['calls','bytes','commands']):raise ValueError('missing provider execution')
   requests+=int(r['commands'])*int(compiled)
  exact+=len(jobs);timed+=sum(r['stage']=='timed'for r in jobs)
  groups=collections.defaultdict(list)
  for r in jobs:
   if r['stage']=='timed':groups[r['fixture'],r['arm'],int(r['block'])].append(r)
  for fixture in fixtures:
   label=fixture['fixture']
   for arm in arms:
    blocks=[];part=[]
    for block in range(24):
     values=groups[label,arm,block]
     if len(values)!=4:raise ValueError('missing timed replay')
     value=sum(int(r['job_ns'])for r in values)/4;blocks.append(value);part.extend(values);rows.append(dict(kind='block_price',fixture=label,case=fixture['case'],source_bytes=fixture['source_bytes'],copy=copy,arm=arm,block=block,mean_job_ns=value,jobs=4))
    mean=sum(blocks)/24;means[copy,label,arm]=mean;q=statistics.quantiles(blocks,n=4,method='inclusive');rows.append(dict(kind='price',fixture=label,case=fixture['case'],source_bytes=fixture['source_bytes'],pack_bytes=fixture['pack_bytes'],copy=copy,arm=arm,mean_job_ns=mean,median_block_ns=statistics.median(blocks),q25_ns=q[0],q75_ns=q[2],jobs=96,scope='whole warm index-pack job including fork/exec/provider/wait; checking outside timer; shared host and guest CPU0; not isolated per-call cost'))
    rows.append(dict(kind='execution_work',fixture=label,copy=copy,arm=arm,jobs=len(part),zlib_API_calls=sum(int(r['calls'])for r in part),provider_bytes=sum(int(r['bytes'])for r in part),provider_requests=sum(int(r['commands'])for r in part),scope='actual receipts; default zlib uninstrumented; API and compiled transport requests have different counts'))
   for arm in arms[:2]:
    for native in arms[2:]:rows.append(dict(kind='native_comparison',fixture=label,case=fixture['case'],source_bytes=fixture['source_bytes'],copy=copy,arm=arm,native=native,ratio=means[copy,label,arm]/means[copy,label,native],extra_job_ns=means[copy,label,arm]-means[copy,label,native]))
   rows.append(dict(kind='forced_gain',fixture=label,copy=copy,percent=100*(1-means[copy,label,'selected']/means[copy,label,'original']),scope='existing proposal forced only for measurement; no retention decision or agent-payback credit'))
  completed+=1
 if(raw/'input-readback.json.gz').exists():rows.append(dict(kind='reused_inputs',**record(raw/'input-readback.json.gz')))
 if(raw/'source-context.json.gz').exists():rows.append(dict(kind='compiler',metric='reused_source_key',value=record(raw/'source-context.json.gz')['compiler_identity']['source_key']))
 for path in sorted(raw.glob('copy-*-command.json.gz')):
  data=record(path)
  if'image_sha256'in data:rows.append(dict(kind='image',source=path.name,sha256=data['image_sha256']))
 for metric in ['orders','scope','source_run','resident_run','selection','source_revision']:rows.append(dict(kind='protocol',metric=metric,value=plan[metric]))
 for metric,value in [('attempted_KVM_boots',state['KVM_boots']),('completed_KVM_boots',completed),('exact_Git_jobs',exact),('timed_Git_jobs',timed),('CRC_boundaries',boundaries),('compiled_provider_requests',requests),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 def span(label,arm,native):
  values=[r['ratio']for r in rows if r['kind']=='native_comparison'and r['fixture']==label and r['arm']==arm and r['native']==native]
  return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 result=f'Uniform64KiB→8MiB: original compiled/native Linux-source ratios {span("uniform-1","original","native-source")}→{span("uniform-128","original","native-source")}; selected four-byte component {span("uniform-1","selected","native-source")}→{span("uniform-128","selected","native-source")}, with8MiB selected/default-zlib {span("uniform-128","selected","native-zlib")}. At8MiB source payload, selected costs {span("source-128","selected","native-source")}x native Linux-source/{span("source-128","selected","native-zlib")}x default zlib; compressed pack sizes are in CSV.'
 text=f'Git index-pack workload-size curve,64KiB/256KiB/2MiB/8MiB nested source and uniform object payloads: {result} {completed}/{state["KVM_boots"]} completed/attempted KVM guests, {exact:,} exact pack/index checks, {boundaries} CRC boundaries and {requests:,} compiled requests. All24 arm orders rotate four positions; allocation/fixture orders reverse in copy2. Existing compiled bodies and public userspace adapter; complete warm-job timing includes fork/exec/dispatch/wait, checking outside timer. Fixed proposal forced for measurement; no new agent decision, payback credit or isolated call/kernel-boot claim. Shared host, HPET, CPU0; generic extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
