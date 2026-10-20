#!/usr/bin/env python3
"""One paragraph and CSV from real OpenSSL application/owned-component runs."""
import argparse,csv,gzip,hashlib,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as stream:return list(csv.DictReader(stream))
def report(raw,prior=(),failed_proposals=()):
 rows=[];prices=[];decisions=[];digests=receipts=0;expected={};future=0
 for repeat in (1,2):
  jobs={}
  for mode in ('native','compiled'):
   label=f'{mode}-{repeat}';directory=raw/label
   if records(raw,label+'/clock.csv')!=[dict(start='hpet',end='hpet')]:raise ValueError('measurement clock changed')
   data=records(raw,label+'/jobs.csv');jobs[mode]=data
   for item in data:
    if item['phase']!='builtin' and int(item['block'])<32:
     rows.append(dict(kind='job',repeat=repeat,**item,scope=mode+' unchanged OpenSSL process, file read, provider and receipt through process exit'))
   for path in directory.glob('*.digest.gz'):
    size=int(path.name.rsplit('-',1)[-1].split('.')[0])
    if size not in expected:
     pattern=bytes((i*29+7)&255 for i in range(256));expected[size]=hashlib.sha256((pattern*((size+255)//256))[:size]).hexdigest()
    digest=gzip.decompress(path.read_bytes()).decode().rsplit('=',1)[-1].strip()
    if digest!=expected[size]:raise ValueError('OpenSSL digest differs: '+str(path))
    digests+=1
   for path in directory.glob('*.provider.csv.gz'):
    size=int(path.name.rsplit('-',1)[-1].split('.')[0]);record=records(directory,path.name.removesuffix('.gz'))
    if len(record)!=1:raise ValueError('provider receipt missing')
    item=record[0];blocks=size//64+(1 if size%64<56 else 2)
    if int(item['compiled'])!=(mode=='compiled') or int(item['input_bytes'])!=size or int(item['source_blocks'])!=blocks or item['failures']!='0' or int(item['initializations'])<1:raise ValueError('source execution receipt differs: '+str(path))
    receipts+=1
   if len(list(directory.glob('*.digest.gz')))!=(1139 if mode=='native' else 1107):raise ValueError('incomplete application jobs')
  native=jobs['native'];compiled=jobs['compiled']
  for phase in ('base','unchanged','proposal'):
   nm=statistics.median(int(r['job_ns'])for r in native if r['phase']==phase and int(r['block'])<32)
   cm=statistics.median(int(r['job_ns'])for r in compiled if r['phase']==phase and int(r['block'])<32)
   bm=statistics.median(int(r['job_ns'])for r in native if r['phase']=='builtin')
   base=statistics.median(int(r['job_ns'])for r in compiled if r['phase']=='base' and int(r['block'])<32)
   item=dict(kind='application_price',repeat=repeat,phase=phase,samples=32,bytes=1048576,native_source_ms=nm/1e6,compiled_ms=cm/1e6,openssl_default_ms=bm/1e6,gain_native_source_percent=100*(1-cm/nm),gain_openssl_default_percent=100*(1-cm/bm),gain_compiled_base_percent=100*(1-cm/base),scope='hot-file OpenSSL dgst; resident component setup separate; fork/exec, stream, provider input/output and receipt included')
   prices.append(item);rows.append(item)
  decision=records(raw,f'compiled-{repeat}/decision.csv')[0];decisions.append(decision)
  rows.append(dict(kind='decision',repeat=repeat,**decision,scope='5% gain, 24/32 wins and 1000-job payback against best native/baseline; charged prefix is a lower bound'))
  future+=int(decision['future_jobs']) if decision['keep']=='0' else 0
 for name,value in [('priced_KVM_boots',4),('checked_application_digests',digests),('provider_receipts',receipts),('original_source_bodies',2),('keeps',sum(int(d['keep'])for d in decisions)),('future_original_compiled_jobs',future),('maximum_blocks_per_export',16),('context_slots',16),('verifier_instruction_limit',1000000),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=name,value=value))
 for attempt in prior:
  attempt=Path(attempt).resolve();clock=json.loads(gzip.decompress((attempt/'attempt-clock.json.gz').read_bytes()));rows.append(dict(kind='earlier_attempt',metric='excluded_KVM_boots',value=len(list(attempt.glob('*/control.rc.gz'))),seconds=clock['host_elapsed_seconds'],scope='native digests pass; verbose verifier log capacity refuses compiled load; charged, not a semantic rejection',raw=str(attempt.relative_to(ROOT))))
 for attempt in failed_proposals:
  attempt=Path(attempt).resolve();log=gzip.decompress((attempt/'proposal-emit.log.gz').read_bytes()).decode();header=json.loads(log.splitlines()[0]);clock=json.loads(gzip.decompress((attempt/'attempt-clock.json.gz').read_bytes()))
  if header['rc']!=1 or 'BPF stack limit is exceeded' not in log or list(attempt.glob('*/control.rc.gz')):raise ValueError('failed proposal evidence differs')
  rows.append(dict(kind='compiler_rejection',metric='BPF_stack_bytes',value=512,seconds=clock['host_elapsed_seconds'],scope='later O3 and leaf-inlining policy fails llc; no KVM execution; extra cost not retroactively charged to earlier decisions',raw=str(attempt.relative_to(ROOT))))
 recovery_path=raw/'attempt-clock.json.gz'
 if recovery_path.exists():
  recovery=json.loads(gzip.decompress(recovery_path.read_bytes()))
  if recovery['failure']=='FileNotFoundError':rows.append(dict(kind='reporting_recovery',metric='original_post_guest_failure',value=recovery['failure'],scope='all four control exits are zero; missing report reader repaired against retained output, no guest rerun'))
 for mode in ('native','compiled'):
  for repeat in (1,2):
   if gzip.decompress((raw/f'{mode}-{repeat}/control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('guest controller failed')
 if prior:
  for name in ('base','proposal'):
   identical=gzip.decompress((Path(prior[0])/(name+'.o.gz')).read_bytes())==gzip.decompress((raw/(name+'.o.gz')).read_bytes())
   if not identical:raise ValueError('logging repair changed object')
   rows.append(dict(kind='logging_repair',metric=name+'_object_identical',value=1,scope='verbose to statistics logging; object bytes unchanged; no instruction or budget change'))
 image=json.loads(gzip.decompress((raw/'compiled-1-command.json.gz').read_bytes()))
 rows.append(dict(kind='image',metric='guest_image_sha256',value=image['image_sha256'],scope='aa8331 existing L1 image; generic verifier extensions present, no budget changes'))
 fields=list(dict.fromkeys(key for row in rows for key in row))
 with(HERE/'results.csv').open('w',newline='')as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 proposal=[r for r in prices if r['phase']=='proposal'];native_gain=[r['gain_native_source_percent']for r in proposal];base_gain=[r['gain_compiled_base_percent']for r in proposal]
 keeps=sum(int(d['keep'])for d in decisions)
 text=(f'Unmodified OpenSSL dgst streams files through two original Linux SHA bodies in a linked BPF component via a provider using the BPF test API; four KVM boots validate {digests:,} digests, including padding boundaries and 1 MiB files. '
       f'Batching gains {min(base_gain):.2f}–{max(base_gain):.2f}% against the original compiled provider and {min(native_gain):.2f}–{max(native_gain):.2f}% against the same bodies rebuilt natively; OpenSSL’s default provider is a separate baseline in [CSV](results.csv). '
       f'Kept {keeps}/2; {future:,} future compiled jobs retain the original. Jobs include process startup, file input, provider transfers and receipts; component setup is separate and agent charges are lower bounds. '
       'State remains component-owned. '+('A later O3/inlining proposal exceeds the 512-byte stack limit during emission and executes no guest. ' if failed_proposals else '')+
       f'Raw `{raw.relative_to(ROOT)}/`; excluded attempts are retained in CSV. The image has generic extensions and a 2,048-subprogram source cap versus upstream 256.\n')
 (HERE/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--prior-attempt',type=Path,action='append',default=[]);p.add_argument('--failed-proposal',type=Path,action='append',default=[]);args=p.parse_args();report(args.raw.resolve(),args.prior_attempt,args.failed_proposal)
