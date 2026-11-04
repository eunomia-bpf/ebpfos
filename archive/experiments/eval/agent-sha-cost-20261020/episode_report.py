#!/usr/bin/env python3
"""Read recorded application jobs and distinguish savings from accounted costs."""
import argparse,csv,gzip,hashlib,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def upper(values):return sorted(values)[len(values)//2]
def report(raw,report_dir=None,*,future_jobs=128,native_default_future=False,include_jobs=True):
 destination=Path(report_dir)if report_dir else HERE;destination.mkdir(parents=True,exist_ok=True)
 rows=[];prices=[];expected={};digests=receipts=keeps=futures=0;horizon=future_jobs;size=64<<20;fees=[];net=[]
 prior=json.loads(gzip.decompress((raw/'prior-cost.json.gz').read_bytes()))
 for repeat in (1,2):
  arms={mode:table(raw/f'{mode}-{repeat}/jobs.csv.gz')for mode in ('native','compiled')};decision=table(raw/f'compiled-{repeat}/decision.csv.gz')[0]
  if int(decision['future_jobs'])!=horizon:raise ValueError('future horizon changed')
  selected=int(decision['keep']);keeps+=selected
  for mode,jobs in arms.items():
   directory=raw/f'{mode}-{repeat}'
   if gzip.decompress((directory/'control.rc.gz').read_bytes()).strip()!=b'0' or table(directory/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('guest/clock failed')
   expected_jobs=((139+horizon*(1+native_default_future))if mode=='native'else 107+horizon*(1+selected))
   paths=list(directory.glob('*.digest.gz'))
   if len(paths)!=expected_jobs or len(jobs)!=expected_jobs:raise ValueError('some jobs are unrecorded')
   for path in paths:
    count=int(path.name.rsplit('-',1)[-1].split('.')[0])
    if count not in expected:
     pattern=bytes((i*29+7)&255 for i in range(256));expected[count]=hashlib.sha256((pattern*((count+255)//256))[:count]).hexdigest()
    if gzip.decompress(path.read_bytes()).decode().rsplit('=',1)[-1].strip()!=expected[count]:raise ValueError('digest differs')
    digests+=1
   receipt_paths=list(directory.glob('*.provider.csv.gz'))
   if len(receipt_paths)!=expected_jobs-(32+horizon*native_default_future if mode=='native'else 0):raise ValueError('provider receipt missing')
   for path in receipt_paths:
    r=table(path)[0];count=int(path.name.rsplit('-',1)[-1].split('.')[0]);chunk=128 if path.name.startswith('proposal-')else 16
    if r['failures']!='0' or int(r['compiled'])!=(mode=='compiled') or int(r['input_bytes'])!=count or int(r['source_blocks'])!=count//64+(1 if count%64<56 else 2):raise ValueError('source receipt differs')
    if count==size and int(r['commands'])!=int(r['initializations'])+size//64//chunk+1:raise ValueError('component batch differs')
    receipts+=1
   future=[r for r in jobs if r['phase']!='builtin'and 20000<=int(r['block'])<20000+horizon]
   phase='proposal'if mode=='compiled'and selected else'base'
   if len(future)!=horizon or any(r['phase']!=phase for r in future):raise ValueError('future selection differs')
   for r in jobs:
    block=int(r['block']);epoch='future'if 20000<=block<20000+horizon or 30000<=block<30000+horizon else'calibration'
    if include_jobs:rows.append(dict(kind='application_job',repeat=repeat,mode=mode,epoch=epoch,**r))
   transitions=table(directory/'transitions.csv.gz')
   if any(int(r['result'])<0 for r in transitions):raise ValueError('publication failed')
   for r in transitions:rows.append(dict(kind='transition',repeat=repeat,mode=mode,**r))
   if mode=='compiled':
    calibration=[r for r in transitions if r['epoch']=='calibration'];counts={phase:sum(r['phase']==phase for r in calibration)for phase in ['proposal','unchanged','restore']}
    if counts!={'proposal':96,'unchanged':96,'restore':128}:raise ValueError('calibration transitions differ')
  measured={phase:[int(next(r['job_ns']for r in arms['compiled']if r['phase']==phase and int(r['block'])==block))for block in range(32)]for phase in ['base','unchanged','proposal']}
  b,c,p=(upper(measured[phase])for phase in ['base','unchanged','proposal']);wins=sum(x*100<=y*95 for x,y in zip(measured['proposal'],measured['base']));cwins=sum(x*100<=y*95 for x,y in zip(measured['proposal'],measured['unchanged']))
  credit=max(0,min(b,c)-p)*horizon;fee=int(decision['setup_ns']);fees.append(fee)
  keep=p*100<=b*95 and p*100<=c*95 and wins>=24 and cwins>=24 and credit>=fee
  if selected!=keep or int(decision['wins'])!=wins or int(decision['control_wins'])!=cwins or abs(int(decision['credit_ns'])-credit)>1:raise ValueError('decision does not follow the fixed rule')
  calibration_cost=sum(int(r['job_ns'])for r in arms['compiled']if not(20000<=int(r['block'])<20000+horizon or 30000<=int(r['block'])<30000+horizon))
  if fee<prior['ns']+calibration_cost:raise ValueError('compiled calibration omitted from fee')
  rows.append(dict(kind='decision',repeat=repeat,**decision,scope=f'controller uses upper-middle medians, displayed prices use midpoint medians; 5 percent and 24/32 wins against both original and unchanged; charged {horizon}-job payback; '+('distinct from earlier 1024-job episodes'if horizon==128 else'predeclared executed horizon')))
  for phase in ['base','unchanged','proposal']:
   get=lambda mode,phase:statistics.median(int(r['job_ns'])for r in arms[mode]if r['phase']==phase and int(r['block'])<32)
   native=get('native',phase);compiled=get('compiled',phase);item=dict(kind='calibration_price',repeat=repeat,phase=phase,native_source_ns=native,compiled_ns=compiled,ratio_native=compiled/native,gain_original_percent=100*(1-compiled/get('compiled','base')),gain_unchanged_percent=100*(1-compiled/get('compiled','unchanged')));prices.append(item);rows.append(item)
  future={mode:[r for r in jobs if r['phase']!='builtin'and 20000<=int(r['block'])<20000+horizon]for mode,jobs in arms.items()}
  native=statistics.median(int(r['job_ns'])for r in future['native']);compiled=statistics.median(int(r['job_ns'])for r in future['compiled']);futures+=horizon
  gross=0
  if selected:
   control={int(r['block'])-30000:int(r['job_ns'])for r in arms['compiled']if 30000<=int(r['block'])<30000+horizon}
   if len(control)!=horizon:raise ValueError('kept candidate has no paired original jobs')
   gross=sum(control[int(r['block'])-20000]-int(r['job_ns'])for r in future['compiled'])
  management=sum(int(r['elapsed_ns'])for r in table(raw/f'compiled-{repeat}/transitions.csv.gz')if r['epoch']=='future');accounted=gross-fee-management;net.append(accounted)
  rows.append(dict(kind='future_price',repeat=repeat,phase='proposal'if selected else'original',future_jobs=horizon,native_source_ns=native,compiled_ns=compiled,ratio_native=compiled/native,gross_benefit_ns=gross,accounted_net_benefit_ns=accounted,future_management_ns=management,scope='every future job timed; rejected candidate receives zero benefit credit; accounted net is an upper bound after omitted historical/monetary costs, not full-cost profit'))
  if native_default_future:
   defaults=[r for r in arms['native']if r['phase']=='builtin'and 20000<=int(r['block'])<20000+horizon]
   if len(defaults)!=horizon or {int(r['block'])for r in defaults}!=set(range(20000,20000+horizon)):raise ValueError('native default future jobs incomplete')
   builtin=statistics.median(int(r['job_ns'])for r in defaults)
   rows[-1].update(openssl_default_ns=builtin,ratio_openssl_default=compiled/builtin,native_source_ratio_openssl_default=native/builtin)
  rows.append(dict(kind='payback_projection',repeat=repeat,metric='break_even_jobs',value=math.ceil(fee/(min(b,c)-p))if min(b,c)>p else'',scope='calibration projection only; does not change the predeclared executed horizon'))
 for metric,value in [('KVM_boots',4),('validated_digests',digests),('validated_receipts',receipts),('keeps',keeps),('compiled_future_jobs',futures),('native_future_jobs',futures),('future_selected_jobs',keeps*horizon),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 if native_default_future:rows.append(dict(kind='count',metric='native_default_future_jobs',value=futures))
 rows.append(dict(kind='cost',metric='search_prefix_ns',value=prior['ns'],scope='earlier measured prefix plus current supplied walltime; historical fixture development, previous omitted calibration, money and token fees excluded'))
 rows.append(dict(kind='cost_scope',metric='omitted_costs',scope='historical development and earlier omitted calibration; compiled guest startup before controller evaluation; later reporting/tests; monetary/token fees. Accounted net benefit is therefore an upper bound on full-cost net benefit.'))
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with(destination/'results.csv').open('w',newline='')as stream:w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 if(destination/'results.csv').stat().st_size>1_000_000:raise ValueError('CSV exceeds 1 MB')
 proposals=[r for r in prices if r['phase']=='proposal'];g=[r['gain_original_percent']for r in proposals];ratios=[r['ratio_native']for r in proposals]
 text=(f'Four KVM boots measure complete 64MiB OpenSSL jobs through the retained hook-free inline SHA component. The proposal gains {min(g):+.2f}–{max(g):+.2f}% against original calibration jobs at {min(ratios):.3f}–{max(ratios):.3f}x separate clean-native source. Fixed gain/win and charged {horizon}-job payback rules keep {keeps}/2; all {futures} compiled and {futures} native future jobs are timed. {digests} digests and {receipts} provider receipts match. Accounted net benefit spans {min(net)/1e9:+.2f}–{max(net)/1e9:+.2f}s; omitted development, startup, reporting and billing costs make this an upper bound. Costs include current search walltime, own native evaluation and compiled calibration. '+('The predeclared 128-job horizon differs from earlier 1024-job studies. 'if horizon==128 else'The horizon was declared before execution. ')+f'[CSV](results.csv) retains decisions, '+('every job and management costs. 'if include_jobs else'management costs; every job remains compressed in raw output. ')+f'Generic verifier extensions and the 2048-versus-upstream256 subprogram cap remain; verifier limits are unchanged. Raw `{raw.relative_to(ROOT)}/`.\n')
 (destination/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress((destination/'results.csv').read_bytes()));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
