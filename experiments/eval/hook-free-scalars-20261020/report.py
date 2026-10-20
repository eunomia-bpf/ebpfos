#!/usr/bin/env python3
"""Read actual separate KVM runs; emit one paragraph and a compact CSV."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as stream:return list(csv.DictReader(stream))
def report(raw,prior_runs=()):
 manifest=records(raw,'manifest.csv');rows=[];prices=[];common=[];matched=0;source_slots={};calls_retained={}
 for item in manifest:
  obj=raw/(item['id']+'.o.gz')
  if not obj.exists():continue
  with tempfile.NamedTemporaryFile(suffix='.o')as stream:
   stream.write(gzip.decompress(obj.read_bytes()));stream.flush()
   symbols=subprocess.check_output(['llvm-nm-18','-S','--defined-only',stream.name],text=True)
   relocs=subprocess.check_output(['llvm-readelf-18','--relocs',stream.name],text=True)
  calls_retained[item['id']]=any('R_BPF_64_32' in line and line.split()[-1]==item['function']for line in relocs.splitlines())
  for line in symbols.splitlines():
   cells=line.split()
   if len(cells)==4 and cells[3]==item['function']:source_slots[item['id']]=int(cells[1],16)//8
 for repeat in (1,2):
  arms={mode:records(raw,f'{mode}-{repeat}/cases.csv')for mode in ('native','compiled')}
  key=lambda row:(row['id'],row['block'],row['count'])
  native={key(row):row for row in arms['native']};compiled={key(row):row for row in arms['compiled']}
  for k,row in compiled.items():
   if k not in native or any(row[field]!=native[k][field]for field in ('seed','result')):raise ValueError('native/compiled result differs: '+str(k))
  matched+=len(compiled)
  for mode in ('native','compiled'):
   clock=records(raw,f'{mode}-{repeat}/clock.csv')
   if clock!=[dict(start='hpet',end='hpet')]:raise ValueError('clocksource differs')
   summary=records(raw,f'{mode}-{repeat}/results.csv')[0]
   if summary['execution_failures']!='0' or int(summary['priced_requests'])!=len(arms[mode]):raise ValueError('incomplete requests')
  admission=records(raw,f'compiled-{repeat}/admission.csv');accepted={r['id']for r in admission if r['status']=='admitted' and calls_retained.get(r['id'])};common.append(accepted)
  for result in admission:
   original=next(row for row in manifest if row['id']==result['id'])
   message=original['reason'];error_class='';instruction=''
   if result['status']=='load_failure':
    sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
    from verifier_diagnostics import verifier_failure,classify
    log=gzip.decompress((raw/f'compiled-{repeat}'/(result['id']+'-verifier.log.gz')).read_bytes()).decode(errors='replace')
    message,instruction=verifier_failure(log);error_class=classify(log)
   result=dict(result);result['driver_instructions']=result.pop('instructions')
   rows.append(dict(kind='admission',repeat=repeat,**result,source_function_instructions=source_slots.get(result['id'],''),direct_source_call_retained=calls_retained.get(result['id'],False),reason=message,error_class=error_class,error_instruction=instruction,raw=str(raw.relative_to(ROOT))))
  for item in manifest:
   if item['id']not in accepted:continue
   if sum(k[0]==item['id']for k in compiled)!=128:raise ValueError('incomplete function population')
   for count in (64,256,4096):
    n=[native[(item['id'],str(block),str(count))]for block in range(32)]
    c=[compiled[(item['id'],str(block),str(count))]for block in range(32)]
    nm=statistics.median(int(r['inner_ns'])/count for r in n);cm=statistics.median(int(r['inner_ns'])/count for r in c)
    price=dict(kind='price',repeat=repeat,id=item['id'],function=item['function'],batch=count,samples=32,native_ns_per_call=nm,compiled_ns_per_call=cm,ratio=cm/nm,
      source_function_instructions=source_slots.get(item['id'],''),native_job_ns=statistics.median(int(r['job_ns'])for r in n),compiled_job_ns=statistics.median(int(r['job_ns'])for r in c),scope='source call plus input recipe, loop, accumulator and two HPET reads; job includes syscall transport; no subtraction')
    rows.append(price);prices.append(price)
   for mode in ('native','compiled'):
    zero=[int(r['inner_ns'])for r in arms[mode]if r['id']==item['id'] and r['count']=='0']
    rows.append(dict(kind='clock_control',repeat=repeat,id=item['id'],function=item['function'],scope=mode+' zero-call clock bracket; not subtracted',clock_ns=statistics.median(zero)))
 common=common[0]&common[1];large=[p for p in prices if p['batch']==4096 and p['id']in common]
 ratios=[p['ratio']for p in large]
 source_bodies=sum(row['reason']!='no source body'for row in manifest)
 for metric,value in [('candidates',len(manifest)),('original_source_bodies',source_bodies),('compiled',sum(r['status']=='ready'for r in manifest)),('common_priced',len(common)),('matched_request_results',matched),('priced_KVM_boots',4),('source_subprogram_cap',2048),('upstream_subprogram_cap',256),('verifier_instruction_limit',1000000)]:
  rows.append(dict(kind='count',metric=metric,value=value,scope='aa8331 existing L1 runtime image, four vCPUs and 1GiB; 1M budget unchanged; generic verifier extensions present'))
 for prior in prior_runs:
  prior=prior.resolve();boots=len(list(prior.glob('*/control.rc.gz')))
  rows.append(dict(kind='earlier_attempt',metric='excluded_KVM_boots',value=boots,scope='excluded from prices; native alignment crash, helper-section packaging or canonical test-run refusal',raw=str(prior.relative_to(ROOT))))
  old_context=json.loads(gzip.decompress((prior/'context.json.gz').read_bytes()));old_image=old_context.get('image',str(ROOT.parent/'canonical/20261006-2d3e88d9f/image.bzImage'))
  for log in sorted(prior.glob('compiled-*/admission.csv.gz')):
   with gzip.open(log,'rt')as stream:
    for result in csv.DictReader(stream):rows.append(dict(kind='earlier_admission',**result,scope='earlier image; excluded from current prices',image=old_image,raw=str(prior.relative_to(ROOT))))
  if(prior/'report.csv.gz').exists():
   with gzip.open(prior/'report.csv.gz','rt')as stream:
    for result in csv.DictReader(stream):
     if result['kind']in ('price','clock_control'):result.update(kind='earlier_'+result['kind'],raw=str(prior.relative_to(ROOT)),native_profiled=int(not(prior/'native-no-fentry.json.gz').exists()));rows.append(result)
  old_sets=[]
  for label in ('compiled-1','compiled-2'):
   if(prior/label/'admission.csv.gz').exists():old_sets.append({r['id']for r in records(prior,label+'/admission.csv')if r['status']=='admitted'})
  if len(old_sets)==2 and old_image==str(json.loads(gzip.decompress((raw/'context.json.gz').read_bytes()))['image']):
   before=old_sets[0]&old_sets[1];gained=common-before
   rows.append(dict(kind='batch_binding_delta',metric='gained_admissions',value=len(gained),reason='; '.join(r['function']for r in manifest if r['id']in gained),scope='same compiler and runtime image; assembly KOperations rebound to executing image BTF, not a compiler-rule gain',raw=str(prior.relative_to(ROOT))))
 command=json.loads(gzip.decompress((raw/'compiled-1-command.json.gz').read_bytes()))
 rows.append(dict(kind='image',metric='actual_guest_image_sha256',value=command['image_sha256'],scope='same image for native/compiled pricing; source cap2048 versus upstream256'))
 if(raw/'native-no-fentry.json.gz').exists():
  clean=json.loads(gzip.decompress((raw/'native-no-fentry.json.gz').read_bytes()));rows.append(dict(kind='native_oracle',metric='fentry_relocations',value=clean['fentry_relocations'],scope=clean['scope']))
 if(raw/'oracle-change-objects.json.gz').exists():
  change=json.loads(gzip.decompress((raw/'oracle-change-objects.json.gz').read_bytes()));rows.append(dict(kind='oracle_change',metric='identical_BPF_objects',value=change['identical'],scope=change['scope'],raw='results/'+change['earlier']))
 fields=list(dict.fromkeys(field for row in rows for field in row))
 with(HERE/'results.csv').open('w',newline='')as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 ratio_text=f'{min(ratios):.3f}–{max(ratios):.3f}x native (median {statistics.median(ratios):.3f}x)' if ratios else 'no common admitted function'
 native_profile_scope='without inherited fentry-call profiling' if (raw/'native-no-fentry.json.gz').exists() else 'with inherited fentry-call profiling (diagnostic only)'
 text=(f'Four separate native/BPF KVM boots price {len(common)}/{source_bodies} original scalar Linux bodies from {len(manifest)} candidate names in both repeats, with {matched:,} matching request results. '
       f'At 4,096 calls per batch, inclusive per-call cost is {ratio_text}; [CSV](results.csv) retains every function, instruction/JIT sizes, refusals, 64/256-call batches and zero-call controls. '
       f'Native uses the same IR bodies {native_profile_scope} in a separate userspace oracle; BPF executes via the test API. Prices include input construction, loop, accumulation and HPET brackets; isolated body/binding costs and application overhead remain unmeasured. '
       f'Original bodies remain separately checked global functions; inputs respect calendar/nonzero bit-count domains. Pricing uses the existing aa8331 runtime image; earlier instrumented-native prices and setup failures stay separate in CSV. Raw `{raw.relative_to(ROOT)}/`.\n')
 (HERE/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'report-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(prior_runs=list(map(str,prior_runs)))).encode()));print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);args=p.parse_args();report(args.raw.resolve(),args.prior_run)
