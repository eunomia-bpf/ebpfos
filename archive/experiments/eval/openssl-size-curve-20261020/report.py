#!/usr/bin/env python3
"""Actual KVM workload-size costs; no agent retention decision."""
import argparse,csv,gzip,hashlib,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SIZES=[0,64,4096,65536,1048576,64<<20]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as f:return list(csv.DictReader(f))
def report(raw,report_dir=None,prior_runs=(),write_raw=True):
 destination=Path(report_dir)if report_dir else HERE;destination.mkdir(parents=True,exist_ok=True);rows=[];digests=receipts=0
 for repeat in (1,2):
  arms={}
  for mode in ('native','compiled'):
   run=raw/f'{mode}-{repeat}';source=str(run.relative_to(ROOT))
   if gzip.decompress((run/'control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('guest failed')
   if records(run,'clock.csv')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock differs')
   jobs=records(run,'jobs.csv');arms[mode]=jobs
   expected_count=6*32*(4 if mode=='native'else 3)+11
   if len(jobs)!=expected_count or len(list(run.glob('*.digest.gz')))!=expected_count:raise ValueError('incomplete size population')
   expected={};seen=set()
   for job in jobs:
    phase=job['phase'];block=int(job['block']);size=int(job['size']);label=f'{phase}-{block}-{size}';key=(phase,block,size)
    if key in seen:raise ValueError('duplicate job')
    seen.add(key)
    if size not in expected:
     pattern=bytes((i*29+7)&255 for i in range(256));expected[size]=hashlib.sha256((pattern*((size+255)//256))[:size]).hexdigest()
    digest=gzip.decompress((run/(label+'.digest.gz')).read_bytes()).decode().rsplit('=',1)[-1].strip()
    if digest!=expected[size]:raise ValueError('digest differs')
    digests+=1
    if phase!='builtin':
     receipt=records(run,label+'.provider.csv')[0];receipts+=1
     if int(receipt['compiled'])!=(mode=='compiled')or receipt['failures']!='0' or int(receipt['source_blocks'])!=size//64+(1 if size%64<56 else 2):raise ValueError('execution receipt differs')
     chunk=128 if phase=='proposal'else 16
     commands=int(receipt['initializations'])+(size//64+chunk-1)//chunk+1
     # Every tested nonzero size is a multiple of the source block length.
     if int(receipt['commands'])!=commands:raise ValueError('component command count differs')
    rows.append(dict(kind='job',repeat=repeat,mode=mode,**job,raw=source))
   if mode=='compiled':
    transitions=records(run,'transitions.csv')
    if len(transitions)!=6*32*10 or any(int(r['result'])<0 for r in transitions):raise ValueError('component transitions differ')
   else:
    if records(run,'transitions.csv'):raise ValueError('native arm used component transitions')
  for size in SIZES:
   medians={}
   for mode,jobs in arms.items():
    for phase in ['base','unchanged','proposal']+(['builtin']if mode=='native'else[]):
     population=[int(j['job_ns'])for j in jobs if j['phase']==phase and int(j['size'])==size and int(j['block'])<32]
     if len(population)!=32:raise ValueError('size/phase population differs')
     medians[mode,phase]=statistics.median(population)
   for phase in ('base','unchanged','proposal'):
    c,n,d=medians['compiled',phase],medians['native',phase],medians['native','builtin']
    rows.append(dict(kind='price',repeat=repeat,phase=phase,size=size,samples=32,compiled_ns=c,native_source_ns=n,native_default_ns=d,ratio_native_source=c/n,ratio_native_default=c/d,gain_base_percent=100*(1-c/medians['compiled','base']),gain_unchanged_percent=100*(1-c/medians['compiled','unchanged']),scope='complete unmodified OpenSSL process: exec, provider load, hot patterned file, component commands and output; publication is outside job window'))
 for metric,value in [('KVM_boots',4),('checked_digests',digests),('checked_provider_receipts',receipts),('sizes',len(SIZES)),('future_jobs',0),('agent_retention_decisions',0)]:rows.append(dict(kind='count',metric=metric,value=value))
 for prior in prior_runs:
  prior=prior.resolve();message=gzip.decompress((prior/'controller.log.gz').read_bytes()).decode(errors='replace');rows.append(dict(kind='earlier_fixture_build_failure',metric='guest_boots',value=len(list(prior.glob('*/control.rc.gz'))),scope=message.split('\n',1)[-1].strip(),raw=str(prior.relative_to(ROOT))))
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()))
 gain_eligible=0
 if plan.get('candidate_run'):
  for repeat in (1,2):
   jobs=records(raw,f'compiled-{repeat}/jobs.csv');arms={p:[int(next(r['job_ns']for r in jobs if r['phase']==p and int(r['block'])==b and int(r['size'])==64<<20))for b in range(32)]for p in ['base','unchanged','proposal']};medians={p:sorted(v)[16]for p,v in arms.items()};wins={p:sum(a*100<=b*95 for a,b in zip(arms['proposal'],arms[p]))for p in ['base','unchanged']};eligible=all(medians['proposal']*100<=medians[p]*95 and wins[p]>=24 for p in ['base','unchanged']);gain_eligible+=eligible
   rows.append(dict(kind='gain_rule_readback',repeat=repeat,metric='qualifies_prior_5percent_24wins_against_both',value=int(eligible),gain_base_percent=100*(1-medians['proposal']/medians['base']),gain_unchanged_percent=100*(1-medians['proposal']/medians['unchanged']),scope='upper-middle medians; original wins '+str(wins['base'])+'/32; unchanged wins '+str(wins['unchanged'])+'/32; calibration readback only, no charged retention or future execution'))
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with(destination/'results.csv').open('w',newline='')as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 originals=[r for r in rows if r['kind']=='price'and r['phase']=='base'];small=[r['ratio_native_source']for r in originals if r['size']==0];large=[r['ratio_native_source']for r in originals if r['size']==64<<20]
 earlier=' Earlier fixture builds ('+', '.join('`'+str(p.resolve().relative_to(ROOT))+'/`'for p in prior_runs)+') stop before KVM and remain separate in CSV.'if prior_runs else ''
 text=f'Four native/BPF KVM boots price complete unmodified OpenSSL jobs at six sizes (0 B, 64 B, 4 KiB, 64 KiB, 1 MiB, 64 MiB), with 32 balanced original/unchanged/proposal triplets per size and repeat. All {digests} digests and {receipts} provider receipts match. Original compiled jobs cost {min(small):.3f}–{max(small):.3f}x clean native source at 0 B and {min(large):.3f}–{max(large):.3f}x at 64 MiB; [CSV](results.csv) records all size/variant medians, native default-provider ratios and individual jobs. Native source runs separately without inherited profiling; compiled components reuse the earlier source bodies and BPF-to-BPF replacements. Sizes rotate across trial blocks, all six variant orders are balanced, and repeat two reverses them. These are hot patterned files through one application, including process/provider setup and command transport; replacement publication is timed separately. This overhead experiment makes no agent retention decision or future-benefit claim. The generic-extension image retains its 2,048-subprogram source cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`.{earlier}\n'
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()))
 if plan.get('candidate_run'):
  proposals=[r for r in rows if r['kind']=='price'and r['phase']=='proposal'and r['size']==64<<20]
  gains=[r['gain_base_percent']for r in proposals];controls=[r['gain_unchanged_percent']for r in proposals];ratios=[r['ratio_native_source']for r in proposals]
  text=(f'Four KVM boots compare the private-helper-inline SHA replacement with original and unchanged controls through unmodified OpenSSL at six sizes, 0 B–64 MiB. All {digests} digests and {receipts} provider receipts match. At 64 MiB the proposal gains {min(gains):+.2f}–{max(gains):+.2f}% against original jobs and {min(controls):+.2f}–{max(controls):+.2f}% against unchanged replacement; complete jobs cost {min(ratios):.3f}–{max(ratios):.3f}x separate clean-native source. [CSV](results.csv) records 32 balanced triplets per size/repeat, all native/default-provider ratios and publication costs. Sizes rotate, all six variant orders are balanced and repeat two reverses them. Source controls, public command and owned layout stay unchanged. These hot-file jobs include process/provider setup and test-API transport; {gain_eligible}/2 repeats clear the prior 5%/24-win rule against both controls; no charged retention or future-benefit claim follows. The generic-extension image retains its 2,048-subprogram cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`; compiled candidate `{Path(plan["candidate_run"]).relative_to(ROOT)}/`.\n')
 (destination/'analysis.md').write_text(text)
 if write_raw:
  (raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'report.csv.gz').write_bytes(gzip.compress((destination/'results.csv').read_bytes()))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);a=p.parse_args();report(a.raw.resolve(),prior_runs=a.prior_run)
