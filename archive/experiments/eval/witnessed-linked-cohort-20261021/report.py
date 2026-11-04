#!/usr/bin/env python3
"""Separate current linked-body admissions and prices from historical prices."""
import argparse,csv,gzip,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;plan=read(raw/'plan.json.gz');state=read(raw/'state.json.gz');rows=[];compiled=admitted=loaded=guests=requests=boundaries=0;ratios=[];prices=[];targets=len(plan['targets']);historical=plan.get('historically_priced',19)
 with gzip.open(raw/'prior-prices.csv.gz','rt')as stream:old=list(csv.DictReader(stream))
 if(raw/'preparation-failure.log.gz').exists():rows.append(dict(kind='harness_preparation_failure',message='prior report schemas differed; repaired before compilation or KVM',source='preparation-failure.log.gz'))
 for target in plan['targets']:
  name=target['function'];folder=raw/name;p=folder/'outcome.json.gz';outcome=read(p)if p.exists()else dict(compiled=False,admitted=False,phase='pending');compiled+=int(outcome['compiled']);admitted+=int(outcome['admitted'])
  paired=folder/'paired';admissions=[]
  for snapshot,source in [('current',paired),('prior',Path(target.get('prior_pair',str(Path(target['source']).parent/'paired'))))]:
   for copy in ['copy-1','copy-2']:
    command=source/(copy+'-command.json.gz')
    if command.exists():rows.append(dict(kind='guest_image',function=name,snapshot=snapshot,copy=copy,image_sha256=read(command)['image_sha256'],source=str(command.relative_to(ROOT))))
  for copy in ['copy-1','copy-2']:
   path=paired/copy/'admission.csv.gz'
   if path.exists():
    with gzip.open(path,'rt')as stream:admissions.extend(dict(r,copy=copy)for r in csv.DictReader(stream))
  fully_loaded=len(admissions)==6 and all(r['status']=='admitted'for r in admissions);loaded+=int(fully_loaded)
  if plan.get('packaging_unchanged'):
   for copy in ['copy-1','copy-2']:
    path=Path(target['prior_pair'])/copy/'admission.csv.gz'
    if not path.exists():continue
    with gzip.open(path,'rt')as stream:prior_admissions={r['arm']:r for r in csv.DictReader(stream)}
    for current in admissions:
     previous=prior_admissions.get(current['arm'])
     if current['copy']!=copy or previous is None:continue
     delta=dict(kind='instruction_delta',function=name,copy=copy,arm=current['arm'],prior_status=previous['status'],status=current['status'],scope='loader-reported slots and stock-JIT size; independently loaded copies, not execution-time attribution')
     for key in ['entry_slots','translated_slots','jit_bytes']:
      delta['prior_'+key]=previous[key];delta[key]=current[key];delta[key+'_delta']=int(current[key])-int(previous[key])
     rows.append(delta)
  rows.append(dict(kind='function_outcome',function=name,compiled=outcome['compiled'],admitted=fully_loaded,paired_complete=outcome['admitted'],stage=outcome['phase'],compiler=plan['compiler_source_key'],prior_compiler=target['prior_compiler'],source_run=target['source'],scope=('historically priced; source, recipe and linking/composition procedure unchanged; admission requires all three arms in both guests'if plan.get('packaging_unchanged')else'historically priced; current recipe and source unchanged, body linking/IR composition changed; admission requires all three arms in both guests')))
  for entry in outcome.get('compiler_results',[]):
   if entry['status']!='ready':rows.append(dict(kind='compiler_failure',function=name,message=entry['reason']))
  if(paired/'state.json.gz').exists():guests+=read(paired/'state.json.gz')['KVM_boots']
  if outcome['admitted']:
   result=ROOT/'.build/wk-whole-kernel/linked-cohort-readback'/raw.name/name;r=subprocess.run([sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/report.py',paired,'--report-dir',result],cwd=ROOT,capture_output=True);r.check_returncode()
   with(result/'results.csv').open()as stream:data=list(csv.DictReader(stream))
   counts={r['metric']:r['value']for r in data if r['kind']=='count'};requests+=int(counts['timed_requests']);boundaries+=int(counts['boundary_checks']);rows.extend(dict(r,function=name)for r in data if r['kind']in['call_price','inclusive_window','stock_jit_call','admission','clock_context'])
   for copy in ['1','2']:
    native=float(next(r['ns_per_call']for r in data if r['kind']=='call_price'and r['arm']=='native'and r['copy']==copy))
    for r in data:
     if r['kind']=='call_price'and r['arm']!='native'and r['copy']==copy:
      price=float(r['ns_per_call']);ratio=price/native;prices.append(price);ratios.append(ratio);before=float(next(v['ns_per_call']for v in old if v['function']==name and v['copy']==copy and v['arm']==r['arm']));rows.append(dict(kind='comparison',function=name,copy=copy,arm=r['arm'],ns_per_call=price,ratio_native=ratio,prior_ns_per_call=before,ratio_prior=price/before,scope=('compiler snapshot comparison, same source/recipe/linking procedure; shared-host timing and independent JIT copies prevent isolated attribution'if plan.get('packaging_unchanged')else'snapshot plus packaging comparison; recorded guest images, shared host and independently loaded copies, not compiler-only causality')))
  elif paired.exists():
   rows.extend(dict(r,kind='admission',function=name)for r in admissions)
   for admission in admissions:
    if admission['status']=='admitted':continue
    p=paired/admission['copy']/(admission['arm']+'-verifier.log.gz')
    if p.exists():
     data=gzip.decompress(p.read_bytes()).decode();lines=[s for s in data.splitlines()if s.strip()and not s.startswith(('verification time','stack depth','processed '))];rows.append(dict(kind='verifier_failure',function=name,copy=p.parent.name,arm=admission['arm'],message=' | '.join(lines[-3:]),verifier_tail=data[-6000:],source=str(p.relative_to(ROOT))))
   if(paired/'state.json.gz').exists():
    failure=read(paired/'state.json.gz').get('error')
    if failure:rows.append(dict(kind='paired_failure',function=name,message=failure))
  if outcome.get('error'):rows.append(dict(kind='harness_failure',function=name,message=outcome['error']))
 for metric,value in [('targets',targets),('compiled',compiled),('fully_loaded_paired_functions',loaded),('currently_priced',admitted),('historically_priced',historical),('coverage_denominator',279),('KVM_attempts',guests),('matching_timed_requests',requests),('boundary_checks',boundaries),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 if plan.get('packaging_unchanged'):
  prior_names={r['function']for r in old if r['arm']!='native'};current_names={r['function']for r in rows if r['kind']=='function_outcome'and r['paired_complete']}
  for metric,value in [('priced_names_gained',len(current_names-prior_names)),('priced_names_lost',len(prior_names-current_names))]:rows.append(dict(kind='count',metric=metric,value=value))
 outcome=f'{min(prices):.3f}–{max(prices):.3f}ns per call and {min(ratios):.3f}–{max(ratios):.3f}x native'if prices else'no admitted prices'
 attribution='The compiler snapshot changed; source, recipes and linking/composition procedure stay fixed. Shared-host timing and independent JIT copies prevent isolated attribution.'if plan.get('packaging_unchanged')else'Changed compiler snapshot, packaging and shared-host runs prevent compiler-only attribution.'
 text=f'Current compiled-unit linking and prepared-IR composition recheck the same {targets} previously priced source bodies, recipes and 16,384-call windows: {compiled}/{targets} compile, {loaded}/{targets} load all paired arms and {admitted}/{targets} complete paired timing, with {outcome}. {guests} real KVM attempts retain {requests:,} matching timed requests and {boundaries:,} boundary checks. The CSV keeps every refusal, both compiler keys, guest image hashes and per-function old/current/native prices; input preparation, loop, hashing and test API remain included. {attribution} No source optimization, WK idiom fix, verifier change or application-benefit claim; {historical}/279 names have historical prices. Canonical generic extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(payload)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',payload),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
