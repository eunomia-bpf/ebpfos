#!/usr/bin/env python3
"""Validate adjacent application pairs, exact digests, source receipts and prices."""
import argparse,csv,gzip,hashlib,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SIZES=[0,64,4096,65536,1048576,64<<20]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as stream:return list(csv.DictReader(stream))
def report(raw,report_dir=None,write_raw=True):
 dest=Path(report_dir)if report_dir else HERE;rows=[];digests=receipts=0;expected={};prices=[];total_pairs=0;first_orders={}
 for repeat in [1,2]:
  directory=raw/f'paired-{repeat}'
  if gzip.decompress((directory/'control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('actual guest failure: '+str(directory))
  if records(directory,'clock.csv')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
  jobs=records(directory,'jobs.csv');indexed={};sequence=[]
  if len(jobs)!=1534 or len(list(directory.glob('*.digest.gz')))!=1534:raise ValueError('incomplete application jobs')
  for job in jobs:
   mode,phase=job['mode'],job['phase'];block,size=int(job['block']),int(job['size']);key=(mode,phase,block,size);label=f'{mode}-{phase}-{block}-{size}'
   if key in indexed:raise ValueError('duplicate application job')
   indexed[key]=job;sequence.append(key)
   if int(job['compiled'])!=(mode=='compiled')or int(job['version'])!=({'base':1,'unchanged':2,'proposal':3,'builtin':1}[phase]):raise ValueError('wrong execution arm')
   if size not in expected:
    pattern=bytes((i*29+7)&255 for i in range(256));expected[size]=hashlib.sha256((pattern*((size+255)//256))[:size]).hexdigest()
   if gzip.decompress((directory/(label+'.digest.gz')).read_bytes()).decode().rsplit('=',1)[-1].strip()!=expected[size]:raise ValueError('digest mismatch')
   digests+=1;item=dict(kind='job',repeat=repeat,**job)
   if phase!='builtin':
    receipt=records(directory,label+'.provider.csv')[0];receipts+=1;chunk=128 if phase=='proposal'else 16
    if receipt['compiled']!=job['compiled']or receipt['failures']!='0'or int(receipt['input_bytes'])!=size or int(receipt['source_blocks'])!=size//64+(1 if size%64<56 else 2):raise ValueError('source execution receipt mismatch')
    # Boundary checks include non-block-aligned files; only calibration sizes are multiples of64.
    if block<36 and int(receipt['commands'])!=int(receipt['initializations'])+(size//64+chunk-1)//chunk+1:raise ValueError('command count differs')
    item.update(source_blocks=receipt['source_blocks'],commands=receipt['commands'],initializations=receipt['initializations'])
   rows.append(item)
  calibration=[key for key in sequence if key[2]<36]
  orders=[['base','unchanged','proposal'],['unchanged','proposal','base'],['proposal','base','unchanged'],['base','proposal','unchanged'],['proposal','unchanged','base'],['unchanged','base','proposal']];wanted=[]
  for block in range(36):
   for position in range(6):
    size=SIZES[(position+block)%6];order=block%6 if repeat==1 else 5-block%6;builtin_first=(block+position+repeat)&1
    if builtin_first:wanted.append(('native','builtin',block,size))
    for i,phase in enumerate(orders[order]):
     first='native'if(block+position+i+repeat)&1 else'compiled';second='compiled'if first=='native'else'native';wanted.extend([(first,phase,block,size),(second,phase,block,size)]);total_pairs+=1;key=(repeat,size,phase,first);first_orders[key]=first_orders.get(key,0)+1
    if not builtin_first:wanted.append(('native','builtin',block,size))
  if calibration!=wanted:raise ValueError('paired adjacency or balanced execution order differs')
  transitions=records(directory,'transitions.csv')
  if len(transitions)!=2160 or any(int(r['result'])<0 for r in transitions):raise ValueError('publication failed')
  for phase,operations in [('proposal',[0,1,2]),('unchanged',[0,1,2]),('restore',[3,4])]:
   for op in operations:
    group=[int(r['elapsed_ns'])for r in transitions if r['phase']==phase and int(r['operation'])==op];rows.append(dict(kind='publication',repeat=repeat,phase=phase,operation=op,samples=len(group),median_ns=statistics.median(group),scope='outside application timing windows'))
  for size in SIZES:
   for phase in ['base','unchanged','proposal']:
    native=[int(indexed['native',phase,b,size]['job_ns'])for b in range(36)];compiled=[int(indexed['compiled',phase,b,size]['job_ns'])for b in range(36)];builtin=[int(indexed['native','builtin',b,size]['job_ns'])for b in range(36)];ratios=[c/n for c,n in zip(compiled,native)];defaults=[c/n for c,n in zip(compiled,builtin)];base=[int(indexed['compiled','base',b,size]['job_ns'])for b in range(36)];unchanged=[int(indexed['compiled','unchanged',b,size]['job_ns'])for b in range(36)]
    item=dict(kind='price',repeat=repeat,size=size,phase=phase,samples=36,native_ns=statistics.median(native),compiled_ns=statistics.median(compiled),default_ns=statistics.median(builtin),paired_ratio_native=statistics.median(ratios),paired_ratio_default=statistics.median(defaults),ratio_min=min(ratios),ratio_max=max(ratios),gain_base_percent=100*(1-statistics.median(compiled)/statistics.median(base)),gain_unchanged_percent=100*(1-statistics.median(compiled)/statistics.median(unchanged)),wins5percent_base=sum(c*100<=b*95 for c,b in zip(compiled,base)),wins5percent_unchanged=sum(c*100<=b*95 for c,b in zip(compiled,unchanged)));rows.append(item);prices.append(item)
    for block,(c,n,d)in enumerate(zip(compiled,native,builtin)):rows.append(dict(kind='pair',repeat=repeat,size=size,phase=phase,block=block,compiled_ns=c,native_ns=n,default_ns=d,paired_ratio_native=c/n,paired_ratio_default=c/d))
 for size in SIZES:
  for phase in ['base','unchanged','proposal']:
   for mode in ['native','compiled']:
    count=sum(first_orders.get((repeat,size,phase,mode),0)for repeat in [1,2])
    if count!=36:raise ValueError('first-mode order not counterbalanced across guests')
    for repeat in [1,2]:rows.append(dict(kind='first_order',repeat=repeat,size=size,phase=phase,mode=mode,value=first_orders.get((repeat,size,phase,mode),0),scope='native/BPF first position balances across both guests, not within each guest'))
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));source=Path(plan['source_run']);context=json.loads(gzip.decompress((source/'source-context.json.gz').read_bytes()))
 rows.extend(dict(kind='compiler_artifact',artifact=name,sha256=value)for name,value in context['compiler'].items())
 if(raw/'reused-input-readback.json.gz').is_file():
  reuse=json.loads(gzip.decompress((raw/'reused-input-readback.json.gz').read_bytes()));rows.extend(dict(kind='reused_binary',artifact=name,bytes_equal=value,source=reuse['source_run'])for name,value in reuse['files'].items())
 for metric,value in [('KVM_boots',2),('checked_digests',digests),('provider_receipts',receipts),('adjacent_source_pairs',total_pairs),('future_jobs',0),('agent_decisions',0),('new_witnessed_names',0)]:rows.append(dict(kind='count',metric=metric,value=value))
 for repeat in [1,2]:rows.append(dict(kind='image',repeat=repeat,sha256=json.loads(gzip.decompress((raw/f'paired-{repeat}-command.json.gz').read_bytes()))['image_sha256']))
 small=[r['paired_ratio_native']for r in prices if r['phase']=='base'and r['size']==0];large=[r['paired_ratio_native']for r in prices if r['phase']=='base'and r['size']==64<<20];proposals=[r for r in prices if r['phase']=='proposal'and r['size']==64<<20];gains=[r['gain_base_percent']for r in proposals];controls=[r['gain_unchanged_percent']for r in proposals];wins=[r['wins5percent_base']for r in proposals];control_wins=[r['wins5percent_unchanged']for r in proposals];losses=sum(r['gain_base_percent']<0 for r in prices if r['phase']=='proposal'and r['size']<64<<20)
 text=f'Two KVM guests interleave native-source and BPF OpenSSL processes in {total_pairs:,} adjacent pairs, with 36 variant-balanced blocks at six sizes; native/BPF first order balances across both guests. All {digests:,} digests and {receipts:,} source receipts match. Original median paired ratios are {min(small):.3f}–{max(small):.3f}x native source at 0 B and {min(large):.3f}–{max(large):.3f}x at 64 MiB. The fixed batch proposal gains {min(gains):+.2f}–{max(gains):+.2f}% against original and {min(controls):+.2f}–{max(controls):+.2f}% against unchanged replacement at 64 MiB; 5%-win counts are {wins}/36 and {control_wins}/36. Smaller jobs regress in {losses}/10 medians. [CSV](results.csv) includes absolute medians, individual pairs and separate publication costs. Original bodies, native provider and BPF objects are reused unchanged. This userspace public-API fixture includes process startup and command transfers. It uses no native kernel hooks; whole-kernel overhead remains unmeasured. No agent retention decision or net-benefit claim; shared-host noise remains possible. Generic-extension cap 2,048 versus upstream 256. Raw `{raw.relative_to(ROOT)}/`; source `{source.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 if write_raw:
  for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
