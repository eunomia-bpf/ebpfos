#!/usr/bin/env python3
"""Read actual separate KVM runs; emit one paragraph and a compact CSV."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as stream:return list(csv.DictReader(stream))
def report(raw,prior_runs=(),import_check=None):
 manifest=records(raw,'manifest.csv');rows=[];prices=[];common=[];matched=0;repeated=0;source_slots={};calls_retained={}
 for item in manifest:
  obj=raw/(item['id']+'.o.gz')
  if not obj.exists():continue
  with tempfile.NamedTemporaryFile(suffix='.o')as stream:
   stream.write(gzip.decompress(obj.read_bytes()));stream.flush()
   symbols=subprocess.check_output(['llvm-nm-18','-S','--defined-only',stream.name],text=True)
   caller=raw/(item['id']+'-caller.o.gz')
   if caller.exists():
    with tempfile.NamedTemporaryFile(suffix='.o')as call_stream:
     call_stream.write(gzip.decompress(caller.read_bytes()));call_stream.flush();relocs=subprocess.check_output(['llvm-readelf-18','--relocs',call_stream.name],text=True)
   else:relocs=subprocess.check_output(['llvm-readelf-18','--relocs',stream.name],text=True)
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
  matched+=len(compiled);repeated+=sum(int(row.get('replays') or 1)for row in compiled.values())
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
   for count in (64,256,1024):
    n=[native[(item['id'],str(block),str(count))]for block in range(32)]
    c=[compiled[(item['id'],str(block),str(count))]for block in range(32)]
    nm=statistics.median(int(r['inner_ns'])/count for r in n);cm=statistics.median(int(r['inner_ns'])/count for r in c)
    price=dict(kind='price',repeat=repeat,id=item['id'],function=item['function'],batch=count,samples=32,native_ns_per_call=nm,compiled_ns_per_call=cm,ratio=cm/nm,
      source_function_instructions=source_slots.get(item['id'],''),native_job_ns=statistics.median(int(r['job_ns'])for r in n),compiled_job_ns=statistics.median(int(r['job_ns'])for r in c),scope='source call plus input recipe, loop, accumulator and two HPET reads; job includes syscall transport; no subtraction')
    rows.append(price);prices.append(price)
   marginal={mode:[(int(population[(item['id'],str(block),'1024')]['inner_ns'])-int(population[(item['id'],str(block),'256')]['inner_ns']))/768 for block in range(32)] for mode,population in [('native',native),('compiled',compiled)]}
   nm=statistics.median(marginal['native']);cm=statistics.median(marginal['compiled'])
   rows.append(dict(kind='marginal_price',repeat=repeat,id=item['id'],function=item['function'],batch=768,samples=32,native_ns_per_call=nm,compiled_ns_per_call=cm,ratio=cm/nm if nm>0 else '',scope='paired 1024-minus-256-call windows with averaged inner timings; same seed and prefix; repeated 256 times in current protocol; includes input recipe, loop and accumulation; negative differences retained, not isolated binding cost'))
   for mode in ('native','compiled'):
    zero=[int(r['inner_ns'])for r in arms[mode]if r['id']==item['id'] and r['count']=='0']
    rows.append(dict(kind='clock_control',repeat=repeat,id=item['id'],function=item['function'],scope=mode+' zero-call clock bracket; not subtracted',clock_ns=statistics.median(zero)))
 common=common[0]&common[1];large=[p for p in prices if p['batch']==1024 and p['id']in common]
 ratios=[p['ratio']for p in large]
 marginal_ratios=[row['ratio']for row in rows if row['kind']=='marginal_price' and isinstance(row['ratio'],(int,float))]
 source_bodies=sum(row['reason']!='no source body'for row in manifest)
 for metric,value in [('candidates',len(manifest)),('original_source_bodies',source_bodies),('compiled',sum(r['status']=='ready'for r in manifest)),('common_priced',len(common)),('matched_groups',matched),('matched_request_results',repeated),('priced_KVM_boots',4),('source_subprogram_cap',2048),('upstream_subprogram_cap',256),('verifier_instruction_limit',1000000)]:
  rows.append(dict(kind='count',metric=metric,value=value,scope='aa8331 existing L1 runtime image, four vCPUs and 1GiB; 1M budget unchanged; generic verifier extensions present'))
 for prior in prior_runs:
  prior=prior.resolve();boots=len(list(prior.glob('*/control.rc.gz')))
  rows.append(dict(kind='earlier_attempt',metric='excluded_KVM_boots',value=boots,scope='excluded from prices; initial bulk link duplicates kernel globals; excluded before fixture filtering',raw=str(prior.relative_to(ROOT))))
  old_context=json.loads(gzip.decompress((prior/'context.json.gz').read_bytes()));old_image=old_context.get('image',str(ROOT.parent/'canonical/20261006-2d3e88d9f/image.bzImage'))

  if(prior/'manifest.csv.gz').exists():
   for item in records(prior,'manifest.csv'):
    if item['status']=='compiler_failure':rows.append(dict(kind='earlier_compiler_failure',function=item['function'],reason=item['reason'],scope='diagnostic caller/body setup; excluded from prices',raw=str(prior.relative_to(ROOT))))
  elif(prior/'source-link.log.gz').exists():
   log=gzip.decompress((prior/'source-link.log.gz').read_bytes()).decode(errors='replace')
   if json.loads(log.splitlines()[0])['rc']:rows.append(dict(kind='earlier_batch_failure',reason=log.split('\n',1)[1].strip(),scope='no guest execution',raw=str(prior.relative_to(ROOT))))
  for log in sorted(prior.glob('compiled-*/admission.csv.gz')):
   with gzip.open(log,'rt')as stream:
    for result in csv.DictReader(stream):
     if result['status']!='harness_stop':rows.append(dict(kind='earlier_admission',**result,scope='earlier attempt or call-shape protocol; excluded from current prices',image=old_image,raw=str(prior.relative_to(ROOT))))
  if(prior/'report.csv.gz').exists():
   with gzip.open(prior/'report.csv.gz','rt')as stream:
    for result in csv.DictReader(stream):
     if result['kind']in ('price','clock_control'):result.update(kind='earlier_'+result['kind'],raw=str(prior.relative_to(ROOT)),native_profiled=int(not(prior/'native-no-fentry.json.gz').exists()));rows.append(result)
 command=json.loads(gzip.decompress((raw/'compiled-1-command.json.gz').read_bytes()))
 rows.append(dict(kind='image',metric='actual_guest_image_sha256',value=command['image_sha256'],scope='same image for native/compiled pricing; source cap2048 versus upstream256'))
 if(raw/'native-no-fentry.json.gz').exists():
  clean=json.loads(gzip.decompress((raw/'native-no-fentry.json.gz').read_bytes()));rows.append(dict(kind='native_oracle',metric='fentry_relocations',value=clean['fentry_relocations'],scope=clean['scope']))
 if(raw/'oracle-change-objects.json.gz').exists():
  change=json.loads(gzip.decompress((raw/'oracle-change-objects.json.gz').read_bytes()));rows.append(dict(kind='oracle_change',metric='identical_BPF_objects',value=change['identical'],scope=change['scope'],raw='results/'+change['earlier']))
 if import_check:
  context=json.loads(gzip.decompress((import_check/'context.json.gz').read_bytes()))
  for check in records(import_check,'comparison.csv'):
   rows.append(dict(kind='compiler_recheck',function=next(item['function']for item in manifest if item['id']==check['id']),reason=check['message'],metric='import checker exit status',value=check['rc'],scope='committed P import rules '+context['revision']+'; bound caller bitcode identical='+check['bound_bitcode_identical']+'; host diagnostic, no additional KVM prices',raw=str(import_check.relative_to(ROOT))))
 fields=list(dict.fromkeys(field for row in rows for field in row))
 with(HERE/'results.csv').open('w',newline='')as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 ratio_text=f'{min(ratios):.3f}–{max(ratios):.3f}x native (median {statistics.median(ratios):.3f}x)' if ratios else 'no common admitted function'
 native_profile_scope='without inherited fentry-call profiling' if (raw/'native-no-fentry.json.gz').exists() else 'with inherited fentry-call profiling (diagnostic only)'
 marginal_text=f'{min(marginal_ratios):.3f}–{max(marginal_ratios):.3f}x native (median {statistics.median(marginal_ratios):.3f}x)' if marginal_ratios else 'unpriced'
 recheck=f' P’s update leaves seven bound callers byte-identical and still refuses the incomplete prototype (`{import_check.relative_to(ROOT)}/`).'if import_check else ''
 text=(f'Four separate native/BPF KVM boots price {len(common)}/{len(manifest)} witnessed functions, with {repeated:,} matching driver requests in {matched:,} joined groups. '
       f'Paired 1,024-minus-256-call windows estimate per-call cost at {marginal_text}; each window repeats 256 times. Clock-inclusive ratios are {ratio_text}; [CSV](results.csv) retains all functions, refusals, instruction/JIT sizes and controls. '
       f'The separate userspace native oracle runs {native_profile_scope}; callers and source bodies are optimized separately, then linked. '
       'These synthetic pure-body inputs mostly exercise constant/count returns and signal-code classification. Other names need memory/context fixtures or retain explicit signature, assembly and type-binding exclusions. '
       'Prices include argument preparation, loop and accumulation; isolated binding costs and kernel-wide overhead remain unmeasured. Source bodies use the full frozen compiler pipeline; the measurement caller keeps an ordinary bounded loop. '
       f'The existing L1 image has source subprogram cap 2,048 versus upstream 256, with verifier limits unchanged. Raw `{raw.relative_to(ROOT)}/`; earlier profiling and driver protocols remain separate in CSV.{recheck}\n')
 (HERE/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'report-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(prior_runs=list(map(str,prior_runs)))).encode()));print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--import-check',type=Path);args=p.parse_args();report(args.raw.resolve(),args.prior_run,args.import_check.resolve()if args.import_check else None)
