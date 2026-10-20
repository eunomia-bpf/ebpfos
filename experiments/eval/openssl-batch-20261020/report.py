#!/usr/bin/env python3
"""Validate version-sized OpenSSL batches and emit one paragraph plus CSV."""
import argparse,csv,gzip,hashlib,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as f:return list(csv.DictReader(f))
def report(raw,prior=(),prior_search=(),failed=()):
 rows=[];prices=[];digests=receipts=keeps=futures=0;expected={}
 for repeat in (1,2):
  arms={mode:records(raw,f'{mode}-{repeat}/jobs.csv')for mode in ('native','compiled')}
  decision=records(raw,f'compiled-{repeat}/decision.csv')[0];keeps+=int(decision['keep']);futures+=int(decision['future_jobs']) if decision['keep']=='1' else 0
  if decision['future_jobs']!='20000':raise ValueError('future horizon differs')
  for mode in ('native','compiled'):
   directory=raw/f'{mode}-{repeat}'
   if gzip.decompress((directory/'control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('controller failure')
   if records(directory,'clock.csv')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock differs')
   for item in arms[mode]:rows.append(dict(kind='job',repeat=repeat,mode=mode,**item))
   digest_paths=list(directory.glob('*.digest.gz'))
   if len(digest_paths)!=(20107 if mode=='compiled' else 139):raise ValueError('incomplete jobs')
   for path in digest_paths:
    size=int(path.name.rsplit('-',1)[-1].split('.')[0])
    if size not in expected:
     pattern=bytes((i*29+7)&255 for i in range(256));expected[size]=hashlib.sha256((pattern*((size+255)//256))[:size]).hexdigest()
    if gzip.decompress(path.read_bytes()).decode().rsplit('=',1)[-1].strip()!=expected[size]:raise ValueError('digest differs: '+str(path))
    digests+=1
   for path in directory.glob('*.provider.csv.gz'):
    size=int(path.name.rsplit('-',1)[-1].split('.')[0]);item=records(directory,path.name.removesuffix('.gz'))[0];blocks=size//64+(1 if size%64<56 else 2)
    if item['failures']!='0' or int(item['compiled'])!=(mode=='compiled') or int(item['input_bytes'])!=size or int(item['source_blocks'])!=blocks:raise ValueError('execution receipt differs')
    # OpenSSL initializes twice; source tail padding is a final extra request.
    phase=path.name.split('-',1)[0];chunk=128 if phase=='proposal' else 16
    if size==1048576 and int(item['commands'])!=int(item['initializations'])+16384//chunk+1:raise ValueError('batch size not executed')
    receipts+=1
  for phase in ('base','unchanged','proposal'):
   get=lambda mode,kind:statistics.median(int(r['job_ns'])for r in arms[mode]if r['phase']==kind and int(r['block'])<32)
   native=get('native',phase);compiled=get('compiled',phase);base=get('compiled','base');builtin=get('native','builtin')
   item=dict(kind='price',repeat=repeat,phase=phase,samples=32,bytes=1048576,native_source_ns=native,compiled_ns=compiled,openssl_default_ns=builtin,gain_base_percent=100*(1-compiled/base),ratio_native=compiled/native,ratio_openssl_default=compiled/builtin,scope='complete hot-file dgst process, provider, BPF test-API transfer and receipts; resident setup separate')
   rows.append(item);prices.append(item)
  rows.append(dict(kind='decision',repeat=repeat,**decision,scope='compiled baseline reference; fixed 5% and 24/32 wins; 20000-job payback charges preparation, native evaluation prefix and prior failed policy; excludes this guest compiled evaluation and untimed fixture construction'))
 for attempt in prior:
  attempt=Path(attempt).resolve();clock=json.loads(gzip.decompress((attempt/'attempt-clock.json.gz').read_bytes()))
  rows.append(dict(kind='charged_prior_attempt',metric='seconds',value=clock['host_elapsed_seconds'],raw=str(attempt.relative_to(ROOT)),scope='earlier O3 policy rejected by BPF stack limit, zero KVM execution'))
 for search in prior_search:
  search=Path(search).resolve();prefixes=[int(records(search,f'compiled-{repeat}/decision.csv')[0]['setup_ns']) for repeat in (1,2)]
  rows.append(dict(kind='charged_prior_search',metric='seconds',value=max(prefixes)/1e9,raw=str(search.relative_to(ROOT)),scope='maximum independent earlier search prefix; includes its prior failed O3 policy; future application jobs excluded'))
  for item in records(search,'report.csv'):
   if item['kind'] in ('price','decision','charged_prior_attempt'):
    item=dict(item);original_kind=item['kind'];item['kind']='earlier_'+original_kind
    if not item.get('raw'):item['raw']=str(search.relative_to(ROOT))
    if original_kind=='price':item['scope']='earlier native oracle retains fentry-call profiling; excluded from current clean prices'
    rows.append(item)
 for attempt in failed:
  attempt=Path(attempt).resolve();log=gzip.decompress((attempt/'proposal-emit.log.gz').read_bytes()).decode();clock=json.loads(gzip.decompress((attempt/'attempt-clock.json.gz').read_bytes()))
  if json.loads(log.splitlines()[0])['rc']!=1 or 'BPF stack limit is exceeded'not in log or list(attempt.glob('*/control.rc.gz')):raise ValueError('compiler rejection evidence differs')
  rows.append(dict(kind='later_compiler_rejection',metric='stack_limit_bytes',value=512,seconds=clock['host_elapsed_seconds'],raw=str(attempt.relative_to(ROOT)),scope='O3 with preserved call boundaries fails during BPF emission; no guest; cost is later than completed batching decisions'))
 for metric,value in [('priced_KVM_boots',4),('checked_digests',digests),('provider_receipts',receipts),('keeps',keeps),('future_selected_jobs',futures),('future_original_jobs',40000-futures),('source_bodies',2),('baseline_max_blocks',16),('proposal_max_blocks',128),('verifier_limit',1000000),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 image=json.loads(gzip.decompress((raw/'compiled-1-command.json.gz').read_bytes()));rows.append(dict(kind='image',metric='sha256',value=image['image_sha256'],scope='existing L1 image, generic extensions present; no verifier budget change'))
 clean=json.loads(gzip.decompress((raw/'native-no-fentry.json.gz').read_bytes()));rows.append(dict(kind='native_oracle',metric='fentry_relocations',value=clean['fentry_relocations'],scope=clean['scope']))
 if(raw/'oracle-change-objects.json.gz').exists():
  change=json.loads(gzip.decompress((raw/'oracle-change-objects.json.gz').read_bytes()));rows.append(dict(kind='oracle_change',metric='identical_final_guest_BPF_objects',value=change['identical'],raw='results/'+change['earlier'],scope=change['scope']))
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with(HERE/'results.csv').open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 selected=[p for p in prices if p['phase']=='proposal'];gains=[p['gain_base_percent']for p in selected];ratios=[p['ratio_native']for p in selected]
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));policy=' O3 optimizes each body while preserving call boundaries.' if plan['optimize_proposal'] else ''
 history_scope=' Earlier identical BPF objects had slower jobs; stable application benefit is not established.' if (raw/'oracle-change-objects.json.gz').exists() else ''
 failure_scope=' A later O3 proposal preserving call boundaries exceeds the 512-byte stack limit during emission, with no execution.' if failed else ''
 text=(f'Unmodified OpenSSL dgst runs two original Linux SHA bodies through a linked BPF component; its proposal advertises 128-block requests instead of 16, with the same owned input/state layout.{policy} Four separate native/BPF KVM boots validate {digests:,} digests and {receipts:,} execution receipts. Complete 1 MiB jobs gain {min(gains):.2f}–{max(gains):.2f}% against the compiled baseline and cost {min(ratios):.3f}–{max(ratios):.3f}x the separately rebuilt native source without inherited fentry-call profiling; OpenSSL’s default provider remains in [CSV](results.csv). Kept {keeps}/2 under fixed gain, win and charged 20,000-job payback rules; {futures:,} future jobs use the proposal and {40000-futures:,} retain the original.{history_scope} Prices include process startup, file input, BPF test-API transfers and receipts; agent costs omit compiled validation and untimed fixture construction, so remain lower bounds.{failure_scope} The image uses generic extensions and source subprogram cap 2,048 versus upstream 256. Raw `{raw.relative_to(ROOT)}/`; charged earlier candidates and compiler failures are retained in CSV.\n')
 (HERE/'analysis.md').write_text(text);(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()));print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--prior-attempt',type=Path,action='append',default=[]);p.add_argument('--prior-search',type=Path,action='append',default=[]);p.add_argument('--failed-proposal',type=Path,action='append',default=[]);a=p.parse_args();report(a.raw.resolve(),a.prior_attempt,a.prior_search,a.failed_proposal)
