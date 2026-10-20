#!/usr/bin/env python3
"""Validate complete streaming jobs, publication decisions, and execution receipts."""
import argparse,csv,gzip,hashlib,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as stream:return list(csv.DictReader(stream))
def upper(values):return sorted(values)[len(values)//2]
def report(raw):
 rows=[];prices=[];digests=receipts=keeps=futures=0;expected={};size=64<<20
 for repeat in (1,2):
  arms={mode:records(raw,f'{mode}-{repeat}/jobs.csv')for mode in ('native','compiled')}
  decision=records(raw,f'compiled-{repeat}/decision.csv')[0];keeps+=int(decision['keep']);futures+=int(decision['keep'])*1024
  if decision['future_jobs']!='1024':raise ValueError('future horizon differs')
  for mode in ('native','compiled'):
   directory=raw/f'{mode}-{repeat}'
   if gzip.decompress((directory/'control.rc.gz').read_bytes()).strip()!=b'0' or records(directory,'clock.csv')!=[dict(start='hpet',end='hpet')]:raise ValueError('guest or clock failed')
   for item in arms[mode]:rows.append(dict(kind='job',repeat=repeat,mode=mode,**item))
   paths=list(directory.glob('*.digest.gz'))
   if len(paths)!=(1131 if mode=='compiled' else 139):raise ValueError('incomplete jobs')
   for path in paths:
    count=int(path.name.rsplit('-',1)[-1].split('.')[0])
    if count not in expected:
     pattern=bytes((i*29+7)&255 for i in range(256));expected[count]=hashlib.sha256((pattern*((count+255)//256))[:count]).hexdigest()
    if gzip.decompress(path.read_bytes()).decode().rsplit('=',1)[-1].strip()!=expected[count]:raise ValueError('digest differs: '+str(path))
    digests+=1
   for path in directory.glob('*.provider.csv.gz'):
    count=int(path.name.rsplit('-',1)[-1].split('.')[0]);item=records(directory,path.name.removesuffix('.gz'))[0]
    blocks=count//64+(1 if count%64<56 else 2);phase=path.name.split('-',1)[0];chunk=128 if phase=='proposal'else 16
    if item['failures']!='0' or int(item['compiled'])!=(mode=='compiled') or int(item['input_bytes'])!=count or int(item['source_blocks'])!=blocks:raise ValueError('receipt differs')
    if count==size and int(item['commands'])!=int(item['initializations'])+size//64//chunk+1:raise ValueError('batch not executed')
    if int(path.name.split('-')[1])>=20000 and count==size and (phase=='proposal')!=(decision['keep']=='1'):raise ValueError('future selection differs')
    receipts+=1
   # One publication per replacement per block, with two mandatory restore operations.
   transitions=records(directory,'transitions.csv')
   for item in transitions:
    if int(item['result'])<0:raise ValueError('publication failed')
    rows.append(dict(kind='transition',repeat=repeat,mode=mode,**item))
   if mode=='compiled':
    selected=int(decision['keep']);counts={phase:sum(r['phase']==phase for r in transitions)for phase in ['proposal','unchanged','restore']}
    if counts!={'proposal':96+3*selected,'unchanged':96,'restore':128+2*selected}:raise ValueError('transition counts differ')
  measured={phase:[int(next(r['job_ns']for r in arms['compiled']if r['phase']==phase and int(r['block'])==block))for block in range(32)]for phase in ['base','unchanged','proposal']}
  p=upper(measured['proposal']);b=upper(measured['base']);c=upper(measured['unchanged'])
  wins=sum(pv*100<=bv*95 for pv,bv in zip(measured['proposal'],measured['base']));cwins=sum(pv*100<=cv*95 for pv,cv in zip(measured['proposal'],measured['unchanged']))
  credit=max(0,min(b,c)-p)*1024
  selected=p*100<=b*95 and p*100<=c*95 and wins>=24 and cwins>=24 and credit>=int(decision['setup_ns'])
  if int(decision['wins'])!=wins or int(decision['control_wins'])!=cwins or int(decision['keep'])!=selected:raise ValueError('policy decision differs')
  prior=json.loads(gzip.decompress((raw/'prior-cost.json.gz').read_bytes()))
  if int(decision['setup_ns'])<prior['ns']+sum(int(r['job_ns'])for r in arms['compiled']):raise ValueError('current evaluation not charged')
  rows.append(dict(kind='derived_payback',repeat=repeat,metric='break_even_jobs',value=math.ceil(int(decision['setup_ns'])/(min(b,c)-p))if min(b,c)>p else '',scope='projection from calibration medians; this horizon was not executed or used to change the fixed 1024-job decision'))
  for phase in ('base','unchanged','proposal'):
   get=lambda mode,phase:statistics.median(int(r['job_ns'])for r in arms[mode]if r['phase']==phase and int(r['block'])<32)
   native=get('native',phase);compiled=get('compiled',phase);base=get('compiled','base');control=get('compiled','unchanged');builtin=get('native','builtin')
   item=dict(kind='price',repeat=repeat,phase=phase,samples=32,bytes=size,native_source_ns=native,compiled_ns=compiled,openssl_default_ns=builtin,gain_base_percent=100*(1-compiled/base),gain_unchanged_percent=100*(1-compiled/control),ratio_native=compiled/native,ratio_openssl_default=compiled/builtin)
   rows.append(item);prices.append(item)
  rows.append(dict(kind='decision',repeat=repeat,**decision,scope='controller uses upper-middle medians, displayed prices use midpoint medians; fixed 5 percent and 24/32 wins against both baseline and unchanged replacement; 1024-job payback, all current compiled evaluation and earlier search charged'))
 for metric,value in [('priced_KVM_boots',4),('checked_digests',digests),('provider_receipts',receipts),('keeps',keeps),('future_selected_jobs',futures),('future_original_jobs',2048-futures),('source_bodies',2),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 for repeat in (1,2):
  image=json.loads(gzip.decompress((raw/f'compiled-{repeat}-command.json.gz').read_bytes()));rows.append(dict(kind='image',repeat=repeat,metric='sha256',value=image['image_sha256']))
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));prior=json.loads(gzip.decompress((raw/'prior-cost.json.gz').read_bytes()))
 rows.append(dict(kind='prior_cost',metric='ns',value=prior['ns'],raw=prior['raw'],scope=prior['scope']+'; earlier receipts exclude their own compiled calibration, so remain lower bounds'))
 rows.append(dict(kind='source',raw=plan['source_run'],scope='actual final guest objects and clean-native shared provider restored unchanged from work.tar.gz; inherited native fentry profiling removed in source run'))
 fields=list(dict.fromkeys(key for row in rows for key in row))
 with(HERE/'results.csv').open('w',newline='')as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 (raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()))
 proposals=[r for r in prices if r['phase']=='proposal'];g=[r['gain_base_percent']for r in proposals];c=[r['gain_unchanged_percent']for r in proposals];n=[r['ratio_native']for r in proposals];d=[r['ratio_openssl_default']for r in proposals]
 text=f'Four KVM boots price unmodified OpenSSL on 64 MiB hot files through two original Linux SHA bodies and hook-free BPF-to-BPF replacements. Six baseline/control/proposal orders are interleaved across 32 windows per repeat. The 128-block proposal gains {min(g):.2f}–{max(g):.2f}% against the original and {min(c):.2f}–{max(c):.2f}% against the unchanged replacement; complete jobs cost {min(n):.3f}–{max(n):.3f}x the separate clean-native source and {min(d):.2f}–{max(d):.2f}x OpenSSL’s default provider. Fixed gain, paired-win and charged 1,024-job payback rules keep {keeps}/2: {futures:,} future jobs select the proposal and {2048-futures:,} retain the original. All {digests:,} digests and {receipts:,} provider receipts match. Prices include process startup, file reads and test-API transfers; charged costs remain lower bounds, excluding historical compiled calibration, fixture authoring and guest startup. This measures one SHA component; whole-kernel evolution remains unmeasured. The image’s 2,048-subprogram cap exceeds upstream’s 256. Raw `{raw.relative_to(ROOT)}/`; [CSV](results.csv).\n'
 (HERE/'analysis.md').write_text(text);packed=gzip.compress(text.encode());(raw/'analysis.md.gz').write_bytes(packed)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);a=p.parse_args();report(a.raw.resolve())
