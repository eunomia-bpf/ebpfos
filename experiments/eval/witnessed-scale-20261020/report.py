#!/usr/bin/env python3
"""Report scaling results, including verifier refusals, without selecting timings."""
import argparse,csv,gzip,io,json,statistics,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def function_code(path):
 with tempfile.NamedTemporaryFile(suffix='.o')as stream:
  stream.write(gzip.decompress(path.read_bytes()));stream.flush()
  obj=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data','--symbols',stream.name]))[0]
 sections={s['Section']['Index']:bytes(s['Section'].get('SectionData',{}).get('Bytes',[]))for s in obj['Sections']};result={}
 for item in obj['Symbols']:
  s=item['Symbol']
  if s['Type']['Name']=='Function':result[s['Name']['Name']]=sections[s['Section']['Value']][s['Value']:s['Value']+s['Size']]
 return result
def report(raw):
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[];priced=set();selected=set();matched=checks=scheduled=identical=0;ratios=[];inclusive=[];refused=set();boots=0;small_boots=small_matched=small_checks=guard_only=0;small_priced=set();jit_boots=0;failures={}
 for item in plan['cohorts']:
  cohort=item['cohort'];source=Path(item['source_run']);selected.update(item['functions']);current=table(raw/cohort/'report.csv.gz');previous=table(source/'report.csv.gz')
  for r in current:
   if r['kind']=='count':
    if r['metric']=='matched_request_results':matched+=int(r['value'])
    if r['metric']=='priced_KVM_boots':boots+=int(r['value'])
   if r['kind']=='boundary_checks':checks+=int(r['value'])
   if r['kind']=='marginal_price':
    priced.add(r['function']);ratios.append(float(r['ratio']))
   if r['kind']=='price' and r['batch']=='16384':inclusive.append(float(r['ratio']))
   if r['kind']=='admission' and r['status']=='load_failure':
    refused.add(r['function']);failures.setdefault((r['error_class'],r['reason']),set()).add(r['function'])
   rows.append(dict(cohort=cohort,evidence='fresh 16384-call ceiling',**r))
  for r in previous:
   if r['function']in item['functions'] and r['kind']in ('price','marginal_price'):
    rows.append(dict(cohort=cohort,evidence='prior 1024-call ceiling; different selected-list indices/seed words, loaded copies and guest windows; context only',**r))
  prior_ids={r['function']:r['id']for r in table(source/'manifest.csv.gz')}
  for r in table(raw/cohort/'manifest.csv.gz'):
   if r['status']!='ready':continue
   current_code=function_code(raw/cohort/(r['id']+'-body.o.gz'));prior_code=function_code(source/(prior_ids[r['function']]+'-body.o.gz'));same=current_code==prior_code;identical+=int(same)
   rows.append(dict(kind='source_code_comparison',cohort=cohort,function=r['function'],metric='source_and_helpers_machine_bytes_identical',value=int(same),scope='ELF function symbol bytes, excluding measurement caller; prior '+str(source.relative_to(ROOT))))
  for repeat in (1,2):
   cases=table(raw/cohort/f'compiled-{repeat}/cases.csv.gz');scheduled+=sum(int(r['count'])*int(r['replays'])for r in cases)
 control_path=raw/'controls.json.gz'
 if control_path.exists():
  for item in json.loads(gzip.decompress(control_path.read_bytes())):
   cohort=item['cohort'];directory=raw/item['label'];current=table(directory/'report.csv.gz')
   for r in current:
    if r['kind']=='count' and r['metric']=='priced_KVM_boots':small_boots+=int(r['value'])
    if r['kind']=='count' and r['metric']=='matched_request_results':small_matched+=int(r['value'])
    if r['kind']=='boundary_checks':small_checks+=int(r['value'])
    if r['kind']=='marginal_price':small_priced.add(r['function'])
    rows.append(dict(cohort=cohort,evidence='fresh same-selection small-bound control; 1024-call ceiling and 256 replays',**r))
   for r in table(directory/'manifest.csv.gz'):
    if r['status']!='ready':continue
    # Compare measurement IR, not compiler output: an observed refusal must
    # not be attributed to count scaling if another caller change slipped in.
    record_path=directory/(r['id']+'-caller-diff.json.gz')
    if(directory/'work/drivers'/(r['id']+'.bc')).exists():
     result=subprocess.run(['llvm-diff-18',str(directory/'work/drivers'/(r['id']+'.bc')),str(raw/cohort/'work/drivers'/(r['id']+'.bc'))],capture_output=True,text=True);record=dict(returncode=result.returncode,text=result.stdout+result.stderr);record_path.write_bytes(gzip.compress(json.dumps(record).encode()))
    else:record=json.loads(gzip.decompress(record_path.read_bytes()))
    text=record['text']
    plus=[line.strip()[1:].strip().replace('16384','1024')for line in text.splitlines()if line.strip().startswith('>')];minus=[line.strip()[1:].strip()for line in text.splitlines()if line.strip().startswith('<')]
    same=record['returncode']==1 and len(plus)==2 and plus==minus and 'icmp ugt i32'in plus[0] and ', 1024,'in plus[0] and 'br i1'in plus[1];guard_only+=int(same)
    (directory/(r['id']+'-caller-diff.log.gz')).write_bytes(gzip.compress(text.encode()))
    rows.append(dict(kind='caller_input_IR_comparison',cohort=cohort,function=r['function'],metric='only_measurement_guard_constant_differs',value=int(same),scope='llvm-diff sees only 1024 versus 16384 bound and its dependent conditional branch; no source IR rewrite'))
 readback=raw/'void/call-readback.json.gz'
 if readback.exists():
  record=json.loads(gzip.decompress(readback.read_bytes()));jit_boots=record['diagnostic_KVM_boots']
  for metric,value in [('native_source_call_relocations',record['native_call_relocations']),('BPF_source_call_relocations',record['bpf_call_relocations']),('stock_JIT_source_calls',len(record['jit_source_calls']))]:rows.append(dict(kind='scaled_noop_call_readback',function=record['source'],metric=metric,value=value,scope='ordinary stock-JIT readback, outside priced windows'))
 for metric,value in [('selected_previously_priced_functions',len(selected)),('scaled_common_priced_functions',len(priced)),('functions_refused_at_scale',len(refused)),('unchanged_compiled_source_closures',identical),('new_witnessed_coverage',0),('matching_scaled_timed_requests',matched),('matching_scaled_boundary_checks',checks),('scheduled_source_calls_in_compiled_timed_requests',scheduled),('scaled_priced_KVM_boots',boots),('small_bound_control_KVM_boots',small_boots),('small_bound_control_priced_functions',len(small_priced)),('small_bound_matching_timed_requests',small_matched),('small_bound_matching_boundary_checks',small_checks),('control_callers_with_only_guard_change',guard_only),('supplemental_stock_JIT_KVM_boots',jit_boots),('fresh_KVM_boots',boots+small_boots+jit_boots),('maximum_calls_per_request',16384),('replays',16)]:rows.append(dict(kind='summary',metric=metric,value=value))
 for (error_class,message),names in sorted(failures.items(),key=lambda item:-len(item[1])):rows.append(dict(kind='scale_failure_cluster',error_class=error_class,reason=message,metric='distinct_functions',value=len(names),scope='; '.join(sorted(names)[:3]),owner_lane='V types'if 'type tag'in message else 'U effects'))
 rows.append(dict(kind='cost',metric='large_bound_runner_seconds',value=json.loads(gzip.decompress((raw/'attempt-clock.json.gz').read_bytes()))['seconds'],scope='large-bound orchestration and measurements; control/JIT phases separate; no agent proposal or retention decision'))
 if(raw/'control-clock.json.gz').exists():rows.append(dict(kind='cost',metric='small_bound_control_seconds',value=json.loads(gzip.decompress((raw/'control-clock.json.gz').read_bytes()))['seconds'],scope='separate control phase; no application selection fee'))
 replay=raw/'diagnostic-replay.json.gz'
 if replay.exists():
  correction=json.loads(gzip.decompress(replay.read_bytes()))
  for name in correction['functions']:rows.append(dict(kind='diagnostic_reader_replay',function=name,reason=correction['message'],error_class=correction['error_class'],metric='additional_KVM_boots',value=0,scope=correction['scope']+'; previous message: '+correction['previous_message']))
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with(HERE/'results.csv').open('w',newline='')as stream:w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 if(HERE/'results.csv').stat().st_size>1_000_000:raise ValueError('CSV exceeds 1 MB')
 price=f'{min(ratios):.3f}–{max(ratios):.3f}x native (median {statistics.median(ratios):.3f}x)'if ratios else 'unpriced'
 inclusive_text=f'{min(inclusive):.3f}–{max(inclusive):.3f}x'if inclusive else 'unpriced'
 control_text=f' {small_boots} small-bound control boots admit/price {len(small_priced)} refused functions; {guard_only} input callers differ only in the bound constant. Controls match {small_matched:,} timed requests and {small_checks:,} boundary checks.'if small_boots else ''
 jit_text=' One additional stock-JIT readback retains the scaled no-op source call.'if jit_boots else ''
 reader_text=' and the host-only correction of optional-note attribution'if replay.exists()else ''
 failure_text='all stop at the 8,193-jump sequence complexity limit'if len(failures)==1 and next(iter(failures))[1]=='The sequence of 8193 jumps is too complex.'else 'verifier failures remain in CSV'
 text=(f'{boots} native/BPF KVM boots test {len(selected)} previously priced witnessed functions at 16,384 calls/request: {len(priced)} admit in both copies, costing {price} in paired 16,384-minus-4,096-call windows; {len(refused)} refuse ({failure_text}). All {identical} source/helper sets retain earlier machine bytes.{control_text} Larger windows match {matched:,} requests against separate unprofiled native source.{jit_text} Costs include input preparation, output handling and loop work (32 blocks, 16 replays). [CSV](results.csv) retains failures, sizes, prices{reader_text}. Earlier prices use different seeds/copies and supply context only. Coverage remains {len(selected)}/279; these fixtures establish neither isolated binding cost, kernel-wide overhead nor application benefit. The generic-extension image retains source subprogram cap 2,048 versus upstream 256 and unchanged instruction limits. Raw `{raw.relative_to(ROOT)}/`.\n')
 (HERE/'analysis.md').write_text(text);packed=lambda path,value:path.write_bytes(gzip.compress(value));packed(raw/'analysis.md.gz',text.encode());packed(raw/'report.csv.gz',(HERE/'results.csv').read_bytes());print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);report(p.parse_args().raw.resolve())
