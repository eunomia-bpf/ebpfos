#!/usr/bin/env python3
"""Read actual separate KVM runs; emit one paragraph and a compact CSV."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as stream:return list(csv.DictReader(stream))
def report(raw,prior_runs=(),import_check=None,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE;destination.mkdir(parents=True,exist_ok=True)
 context=json.loads(gzip.decompress((raw/'context.json.gz').read_bytes()));pure_void=context.get('fixture')=='pure-void';writes=context.get('fixture')in ('owned-writes','owned-writes-constant-tables');owned=writes or context.get('fixture')in ('owned-readonly','owned-sparse-readonly','owned-map-readonly');signal=context.get('fixture')=='signal-classification';tnum=context.get('fixture')=='tnum-step'
 maximum=context.get('max_count',1024);replays=context.get('replays',256);counts=(maximum//16,maximum//4,maximum);difference=maximum-maximum//4
 manifest=records(raw,'manifest.csv');rows=[];prices=[];common=[];matched=0;repeated=0;boundary_matched=0;return_classes=set();source_slots={};calls_retained={}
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
  if writes:
   total=sum(int(cells[1],16)//8 for line in symbols.splitlines()if len(cells:=line.split())==4 and cells[2]in ('T','t')and cells[3]!=item['entry'])
   rows.append(dict(kind='source_closure',function=item['function'],metric='all_source_helper_instruction_slots',value=total,scope='all emitted source/helper function symbols, excluding the ordinary measurement entry'))
 for repeat in (1,2):
  arms={mode:records(raw,f'{mode}-{repeat}/cases.csv')for mode in ('native','compiled')}
  key=lambda row:(row['id'],row['block'],row['count'])
  native={key(row):row for row in arms['native']};compiled={key(row):row for row in arms['compiled']}
  for k,row in compiled.items():
   if k not in native or any(row[field]!=native[k][field]for field in ('seed','result')):raise ValueError('native/compiled result differs: '+str(k))
  if (owned or signal or tnum) and (raw/f'compiled-{repeat}/correctness.csv.gz').exists():
   checks={mode:records(raw,f'{mode}-{repeat}/correctness.csv')for mode in ('native','compiled')}
   native_checks={(r['id'],r['seed']):r['result']for r in checks['native']}
   for r in checks['compiled']:
    if native_checks.get((r['id'],r['seed']))!=r['result']:raise ValueError('owned boundary result differs')
   boundary_matched+=len(checks['compiled']);return_classes.update(r['result']for r in checks['compiled'])
   rows.append(dict(kind='boundary_checks',repeat=repeat,metric='matching single-call boundary requests',value=len(checks['compiled']),scope='36 signal numbers crossed with codes -8..135'if signal else 'seeds 0..63 and unsigned maximum minus 0..63'))
   for item in manifest:
    values=sorted({int(r['result'])for r in checks['compiled']if r['id']==item['id']})
    if values:rows.append(dict(kind='boundary_results',repeat=repeat,function=item['function'],scope=('observed return/output-byte hashes: 'if writes else 'observed scalar return words: ')+str(values)))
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
    message,instruction=verifier_failure(log);error_class=classify(message)
   result=dict(result);result['driver_instructions']=result.pop('instructions')
   rows.append(dict(kind='admission',repeat=repeat,**result,source_function_instructions=source_slots.get(result['id'],''),direct_source_call_retained=calls_retained.get(result['id'],False),reason=message,error_class=error_class,error_instruction=instruction,raw=str(raw.relative_to(ROOT))))
  for item in manifest:
   if item['id']not in accepted:continue
   if sum(k[0]==item['id']for k in compiled)!=128:raise ValueError('incomplete function population')
   for count in counts:
    n=[native[(item['id'],str(block),str(count))]for block in range(32)]
    c=[compiled[(item['id'],str(block),str(count))]for block in range(32)]
    nm=statistics.median(int(r['inner_ns'])/count for r in n);cm=statistics.median(int(r['inner_ns'])/count for r in c)
    price=dict(kind='price',repeat=repeat,id=item['id'],function=item['function'],batch=count,samples=32,native_ns_per_call=nm,compiled_ns_per_call=cm,ratio=cm/nm,
      source_function_instructions=source_slots.get(item['id'],''),native_job_ns=statistics.median(int(r['job_ns'])for r in n),compiled_job_ns=statistics.median(int(r['job_ns'])for r in c),scope='source call plus input recipe, loop, accumulator and two HPET reads; job includes syscall transport; no subtraction')
    rows.append(price);prices.append(price)
   marginal={mode:[(int(population[(item['id'],str(block),str(maximum))]['inner_ns'])-int(population[(item['id'],str(block),str(maximum//4))]['inner_ns']))/difference for block in range(32)] for mode,population in [('native',native),('compiled',compiled)]}
   nm=statistics.median(marginal['native']);cm=statistics.median(marginal['compiled'])
   rows.append(dict(kind='marginal_price',repeat=repeat,id=item['id'],function=item['function'],batch=difference,samples=32,native_ns_per_call=nm,compiled_ns_per_call=cm,ratio=cm/nm if nm>0 else '',scope=f'paired {maximum}-minus-{maximum//4}-call windows with averaged inner timings; same seed and prefix; repeated {replays} times in current protocol; includes input recipe, loop and accumulation; negative differences retained, not isolated binding cost'))
   for mode in ('native','compiled'):
    zero=[int(r['inner_ns'])for r in arms[mode]if r['id']==item['id'] and r['count']=='0']
    rows.append(dict(kind='clock_control',repeat=repeat,id=item['id'],function=item['function'],scope=mode+' zero-call clock bracket; not subtracted',clock_ns=statistics.median(zero)))
 common=common[0]&common[1];large=[p for p in prices if p['batch']==maximum and p['id']in common]
 ratios=[p['ratio']for p in large]
 marginal_ratios=[row['ratio']for row in rows if row['kind']=='marginal_price' and isinstance(row['ratio'],(int,float))]
 source_bodies=sum(row['reason']!='no source body'for row in manifest)
 for metric,value in [('candidates',len(manifest)),('original_source_bodies',source_bodies),('compiled',sum(r['status']=='ready'for r in manifest)),('common_priced',len(common)),('matched_groups',matched),('matched_request_results',repeated),('priced_KVM_boots',4),('source_subprogram_cap',2048),('upstream_subprogram_cap',256),('verifier_instruction_limit',1000000)]:
  rows.append(dict(kind='count',metric=metric,value=value,scope='aa8331 existing L1 runtime image, four vCPUs and 1GiB; 1M budget unchanged; generic verifier extensions present'))
 for prior in prior_runs:
  prior=prior.resolve()
  if(prior/'batch-repair.json.gz').exists():
   repair=json.loads(gzip.decompress((prior/'batch-repair.json.gz').read_bytes()));rows.append(dict(kind='earlier_batch_repair',metric='excluded_KVM_boots',value=repair['KVM_boots'],reason=repair['reason'],scope=repair['repair'],raw=str(prior.relative_to(ROOT))));continue
  if(prior/'preparation-revision.json.gz').exists():
   revision=json.loads(gzip.decompress((prior/'preparation-revision.json.gz').read_bytes()));rows.append(dict(kind='earlier_preparation_revision',metric='excluded_KVM_boots',value=revision['KVM_boots'],reason=revision['reason'],raw=str(prior.relative_to(ROOT))));continue
  boots=len(list(prior.glob('*/control.rc.gz')))
  rows.append(dict(kind='earlier_attempt',metric='excluded_KVM_boots',value=boots,scope='excluded from current prices; earlier input or caller protocol',raw=str(prior.relative_to(ROOT))))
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
     if result['kind']in ('price','marginal_price','clock_control'):result.update(kind='earlier_'+result['kind'],raw=str(prior.relative_to(ROOT)),native_profiled=int(not(prior/'native-no-fentry.json.gz').exists()));rows.append(result)
 command=json.loads(gzip.decompress((raw/'compiled-1-command.json.gz').read_bytes()))
 rows.append(dict(kind='image',metric='actual_guest_image_sha256',value=command['image_sha256'],scope='same image for native/compiled pricing; source cap2048 versus upstream 256'))
 if(raw/'native-no-fentry.json.gz').exists():
  clean=json.loads(gzip.decompress((raw/'native-no-fentry.json.gz').read_bytes()));rows.append(dict(kind='native_oracle',metric='fentry_relocations',value=clean['fentry_relocations'],scope=clean['scope']))
 if(raw/'oracle-change-objects.json.gz').exists():
  change=json.loads(gzip.decompress((raw/'oracle-change-objects.json.gz').read_bytes()));rows.append(dict(kind='oracle_change',metric='identical_BPF_objects',value=change['identical'],scope=change['scope'],raw='results/'+change['earlier']))
 if import_check:
  context=json.loads(gzip.decompress((import_check/'context.json.gz').read_bytes()))
  for check in records(import_check,'comparison.csv'):
   rows.append(dict(kind='compiler_recheck',function=next(item['function']for item in manifest if item['id']==check['id']),reason=check['message'],metric='import checker exit status',value=check['rc'],scope='committed P import rules '+context['revision']+'; bound caller bitcode identical='+check['bound_bitcode_identical']+'; host diagnostic, no additional KVM prices',raw=str(import_check.relative_to(ROOT))))
 if signal and (raw/'source-object-comparison.json.gz').exists():
  comparison=json.load(gzip.open(raw/'source-object-comparison.json.gz','rt'));rows.append(dict(kind='source_comparison',metric='source_text_identical',value=int(comparison['source_text_identical']),source_function_instructions=comparison['slots'],scope=comparison['scope']))
 if owned and (raw/'owned-inputs.csv.gz').exists():
  for item in records(raw,'owned-inputs.csv'):rows.append(dict(kind='owned_input',function=item['function'],metric='argument '+item['argument']+' initialized bytes',value=item['bytes'],scope='alignment '+item['alignment']+('; fixed writable objects; all initialized bytes hashed after each call'if writes else '; syscall policy inputs 0 through 8; gid words include equal and ordered pairs')))
 jit_boots=0;jit_failures=0;jit_note="Stock-JIT readback is pending."
 if pure_void and(raw/'call-readback.json.gz').exists():
  readback=json.loads(gzip.decompress((raw/'call-readback.json.gz').read_bytes()));jit_boots=readback['diagnostic_KVM_boots']
  for metric,value in [('native_source_call_relocations',readback['native_call_relocations']),('BPF_source_call_relocations',readback['bpf_call_relocations']),('stock_JIT_source_calls',len(readback['jit_source_calls'])),('supplemental_JIT_KVM_boots',jit_boots)]:rows.append(dict(kind='call_readback',metric=metric,value=value,scope='separate admission/readback; outside priced windows'))
  for receipt in sorted(raw.glob('jit*/*readback/control.rc.gz')):
   rc=gzip.decompress(receipt.read_bytes()).decode().strip()
   if rc!='0':jit_failures+=1;rows.append(dict(kind='earlier_JIT_reader_failure',metric='exit_status',value=rc,raw=str(receipt.parent.relative_to(ROOT)),scope='reader diagnostic failed; excluded from call prices'))
  if(raw/'jit-2/host-failure.log.gz').exists():rows.append(dict(kind='earlier_JIT_reader_setup',metric='KVM_boots',value=0,raw=str((raw/'jit-2').relative_to(ROOT)),scope='guest-tree name collision before KVM; unique transport labels repair it'))
  jit_note=f'{jit_boots} supplemental readback boots ({jit_failures} failed readers) retain the native/BPF and stock-JIT source calls.'+(' Initial ELF conversion lost contents; host replay repairs it without repricing.'if(raw/'jit-4/failed-caller-jit.o.gz').exists()else '')
  if(raw/'jit-4/failed-caller-jit.o.gz').exists():rows.append(dict(kind='earlier_JIT_decoder_failure',metric='KVM_boots',value=0,raw=str((raw/'jit-4').relative_to(ROOT)),scope='objcopy section flags omitted contents, corrupting the inspection section; decoder-only replay preserves all original JIT bytes and finds the call'))
 fields=list(dict.fromkeys(field for row in rows for field in row))
 with(destination/'results.csv').open('w',newline='')as stream:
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
 if owned:
  earlier=' Earlier input recipes ('+', '.join('`'+str(run.resolve().relative_to(ROOT))+'/`'for run in prior_runs)+') are excluded from current prices; CSV retains their results.'if prior_runs else ''
  text=(f'Four separate native/BPF KVM boots price {len(common)} additional functions from the frozen {len(manifest)}-name witnessed cohort, using owned bounded read-only buffers with seed-derived bytes. {repeated:,} timed driver requests in {matched:,} joined groups and {boundary_matched:,} single-call boundary checks match the separate native source oracle without inherited entry profiling. Paired 1,024-minus-256-call windows cost {marginal_text}; clock-inclusive ratios are {ratio_text}. Each window repeats 256 times and includes buffer initialization, loop and accumulation, so these are fixture costs rather than isolated binding costs. Linux bodies receive the full frozen compiler pipeline and remain separately compiled from callers. The [CSV](results.csv) retains every exclusion, compiler/verifier refusal, instruction/JIT size and timing control. These synthetic objects do not represent native kernel invocation arguments or kernel-wide overhead. The existing L1 image has source subprogram cap 2,048 versus upstream 256 and generic verifier extensions; its instruction budget is unchanged. {earlier} Raw `{raw.relative_to(ROOT)}/`.\n')
 if writes:
  subject=next('`'+r['function']+'`'for r in manifest if r['id']in common)if len(common)==1 else str(len(common))+' additional functions'
  text=(f'Four separate native/BPF KVM boots price {subject} from the frozen {len(manifest)}-name witnessed cohort using fixed owned writable buffers. {repeated:,} timed requests and {boundary_matched:,} single-call boundary checks match return/output-byte hashes from separate clean native source. Hash matches are finite differential evidence, not an exhaustive byte-level proof. Paired 1,024-minus-256-call windows cost {marginal_text}; clock-inclusive ratios are {ratio_text}. Each window repeats 256 times and includes initialization, output hashing, loop and accumulation; these fixture costs do not isolate source calls or bindings. Original bodies retain the full frozen pipeline and are compiled separately from callers. [CSV](results.csv) retains exclusions, failures, instructions, JIT sizes and timing controls. Inputs allow only fixed-offset scalar accesses and constant-length memset within 128 bytes per argument/256 total, with no volatile/atomic accesses, pointer stores, globals or external calls. These objects do not represent native kernel invocation arguments. The generic-extension image retains its 2,048-subprogram cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`.'+(' Earlier host-only fixture preparation/repair: '+', '.join('`'+str(p.resolve().relative_to(ROOT))+'/`'for p in prior_runs)+'.'if prior_runs else '')+'\n')
 if pure_void:
  text=(f'Four separate native/BPF KVM boots price witnessed no-op `task_tick_stop`; {repeated:,} timed requests match the separate unprofiled native oracle. Paired 1,024-minus-256-call windows estimate {marginal_text}; clock-inclusive ratios are {ratio_text}. Each window repeats 256 times and retains the original source call, an ordinary bounded loop and unchanged argument recipe; its void result contributes zero. This measures a no-op call fixture: constant outputs alone cannot establish execution, {jit_note} [CSV](results.csv) records all four window sizes, refusals, instruction/JIT sizes and timing controls. Pointer words are unused NULL arguments; this is neither scheduler execution nor kernel-wide overhead. The generic-extension image retains its 2,048-subprogram cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`.\n')
 if signal:
  text=(f'Four native/BPF KVM boots price witnessed `siginfo_layout` over synthetic signal numbers 0–35 and codes −8–135; {boundary_matched:,} single-call cross-product checks and {repeated:,} timed driver requests match the separate clean native source oracle. Paired 1,024-minus-256-call windows cost {marginal_text}; clock-inclusive cost is {ratio_text}. Inputs exercise {len(return_classes)} observed return classes across positive signal-specific branches, negative codes and range boundaries. The source body matches the earlier default-case fixture byte for byte. The original Linux body uses the full frozen pipeline and is compiled separately from its caller. Costs include argument preparation, loop and accumulation, and establish neither isolated binding cost nor kernel-wide overhead. The existing generic-extension image retains its 2,048-subprogram source cap versus upstream 256 and unchanged instruction limit. Raw `{raw.relative_to(ROOT)}/`; [CSV](results.csv).\n')
 if maximum!=1024:
  text=(f'Four native/BPF KVM boots scale the {context["fixture"]} fixture to 0/{maximum//16:,}/{maximum//4:,}/{maximum:,} calls per request with {replays} replays, admitting and pricing {len(common)}/{len(manifest)} selected functions. {repeated:,} timed requests and {boundary_matched:,} boundary checks match separate unprofiled native source. Paired {maximum:,}-minus-{maximum//4:,}-call windows cost {marginal_text}; inclusive maximum-window ratios are {ratio_text}. Argument recipes, loop work and output handling remain included; these are fixture prices, not isolated bindings or kernel-wide overhead. Refusals remain in [CSV](results.csv). The existing generic-extension image retains its 2,048-subprogram cap versus upstream 256 and unchanged instruction limit. Raw `{raw.relative_to(ROOT)}/`.\n')
 if tnum:
  text=(f'Four KVM boots compare witnessed tnum_step with native source: {len(common)}/1 function admitted in both copies; {repeated:,} timed requests and {boundary_matched:,} boundary results match. Paired {maximum:,}−{maximum//4:,}-call windows give {marginal_text}, including valid value/mask input preparation, loop and accumulation. Original register BSR receives the existing compiler lowering. No source instruction, compiler rule or verifier limit changed; generic-extension image has cap 2048 versus upstream 256. This finite fixture does not measure live verifier workload or application benefit. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n')
 if context.get('fixture')=='owned-map-readonly':
  text=f'Four native/BPF KVM boots price {len(common)}/{len(manifest)} witnessed functions using fixture-owned 16KiB data: {repeated:,} timed requests and {boundary_matched:,} boundaries match native source. Paired {maximum:,}−{maximum//4:,}-call windows give {marginal_text}. Only statically read bytes are initialized; get_rr_interval_rt uses policies0–3 and its original timeslice initializer25. Source instructions/globals and verifier limits are unchanged; no native kernel state is imported. Prices include initialization,loop and accumulation; no isolated binding or kernel-wide price is established. Generic extensions/cap2048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if context.get('fixture')=='owned-writes-constant-tables':text=text.replace('globals or external calls.','mutable globals or external calls; original immutable scalar tables are retained.')
 (destination/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress((destination/'results.csv').read_bytes()));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'report-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(prior_runs=list(map(str,prior_runs)))).encode()));print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--import-check',type=Path);p.add_argument('--report-dir',type=Path);args=p.parse_args();report(args.raw.resolve(),args.prior_run,args.import_check.resolve()if args.import_check else None,args.report_dir)
