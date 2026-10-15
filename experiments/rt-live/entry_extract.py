#!/usr/bin/env python3
"""Extract real-entry group publication and bounded live scalar comparisons."""
import argparse,collections,csv,gzip,io,json,math,re,statistics
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--pair',type=Path,help='entry_run.py output directory; omitted for the original retained run')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(path):return gzip.decompress(path.read_bytes()).decode()
 def data(path):return json.loads(read(path))
 def rows(path):return list(csv.DictReader(io.StringIO(read(path))))
 def save(name,items):
  items=list(items)
  if not items:return
  path=a.out/(name+'.csv')
  with path.open('w')as f:
   writer=csv.DictWriter(f,fieldnames=list(items[0]));writer.writeheader();writer.writerows(items)
  assert path.stat().st_size<=1000000,path
 def quantile(values,fraction):
  return sorted(values)[max(0,math.ceil(len(values)*fraction)-1)]if values else ''
 def median(values):return statistics.median(values)if values else ''
 selection=data(a.raw/'entry-inputs/selection.json.gz');abi=data(a.raw/'entry-inputs/abi.json.gz');sites=data(a.raw/'entry-inputs/sites.json.gz');identity=data(a.raw/'entry-inputs/context.json.gz')
 originals={x['function']for x in selection};metadata={x['function']:x for x in sites['entries']};capacity=len(metadata)
 assert len(originals)==abi['members'] and capacity and set(metadata)<=originals
 summaries={};folders={};journals={};timings={};counters={};slot_names={};events={};workloads=[];admissions=[]
 for arm in ['native','compiled','failure']:
  folder=(a.pair/arm if a.pair else a.raw/('entry-kvm-04-'+arm))/arm;folders[arm]=folder
  summary=data(folder/'summary.json.gz');summaries[arm]=summary
  assert read(folder/'clock-before.gz').strip()==read(folder/'clock-after.gz').strip()=='tsc'
  kernel=read(folder/'kernel.log.gz');assert 'Oops:'not in kernel and 'Kernel panic'not in kernel
  rc=int(read(folder/'controller.rc.gz'));journal=rows(folder/'journal.csv.gz');journals[arm]=journal
  if arm=='failure':
   assert summary['injected_failure']and rc==1 and summary['errors']==2
   recovery=[x for x in journal if x['step']=='workload-failed-rollback'];assert recovery and all(x['result']=='0'and x['active_version']=='0'for x in recovery)
  else:assert rc==0 and summary['errors']==0
  if arm!='native':
   assert journal[-1]['step']=='close'and journal[-1]['result']=='0'and journal[-1]['active_version']=='-1'
   for label in ['first','second']:
    assert data(folder/(label+'.json.gz'))['rc']==0
    log=read(folder/(label+'.verifier.gz'));safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe",log));processed=int(re.search(r'processed (\d+) insns \(limit 1000000\)',log)[1]);assert originals<=safe
    admissions.append(dict(arm=arm,version=label,originals_checked=len(originals&safe),support_globals_checked=len(safe-originals),processed=processed,limit=1000000,rc=0))
  actual=[x for x in read(folder/'controller.log.gz').splitlines()if re.fullmatch(r'live-update \d+|input',x)]
  block=[line for i in range(16)for line in ['live-update '+str(i),'input']]
  assert actual==block*(len(actual)//len(block))+block[:len(actual)%len(block)]
  if arm!='failure':assert len(actual)%len(block)==0
  workloads.append(dict(arm=arm,controller_rc=rc,expected_failure=arm=='failure',errors=summary['errors'],complete_busybox_blocks=len(actual)//32,partial_lines=len(actual)%32,block_contents_match=True,clock_before='tsc',clock_after='tsc'))
  if arm=='failure':continue
  durations=collections.defaultdict(list);counts={}
  for row in rows(folder/'timing.csv.gz'):
   key=(row['function'],int(row['version']),int(row['cpu']));value={name:int(row[name])for name in ['entries','exits','total','unpaired','migrated','switched','entry_lost','omitted','recorded','record_omitted']}
   if key in counts:assert counts[key]==value
   counts[key]=value
   if row['ns']:durations[key[:2]].append(int(row['ns']))
  timings[arm]=durations;counters[arm]=counts
  names={}
  for row in rows(folder/'observer-misses.csv.gz'):
   slot=int(row['slot']);name=row['function'];assert slot not in names or names[slot]==name;names[slot]=name
  slot_names[arm]=names;events[arm]=collections.defaultdict(lambda:collections.defaultdict(list))
  for row in rows(folder/'records.csv.gz'):
   slot=int(row['slot']);name=names[slot];definition=metadata[name]
   assert definition['scalar_differential']and row['argument_status']==row['result_status']=='0'
   widths=definition['argument_bits'];assert int(row['arguments_count'])>=len(widths)
   arguments=tuple(int(row['arg'+str(i)])&((1<<width)-1)for i,width in enumerate(widths))
   bits=definition['result_bits'];result=int(row['result'])&((1<<bits)-1)if bits else 0
   version=0 if arm=='native'else slot//capacity+1
   events[arm][name,version][arguments].append((result,int(row['duration'])))
  assert sum(x['recorded']for x in counts.values())==sum(len(v)for cases in events[arm].values()for v in cases.values())
 accepted={x['step'].removeprefix('prepare-only-')for x in journals['compiled']if x['step'].startswith('prepare-only-')and x['result']=='0'}
 if not accepted:accepted=set(metadata)
 assert accepted<=set(metadata) and len(accepted)==summaries['compiled']['cells']==summaries['failure']['cells']
 assert summaries['compiled']['observers']==2*len(accepted)and summaries['native']['observers']==capacity
 for label,state,result in [('native-to-first',1,0),('stale-from',1,-116),('first-to-second',2,0),('cancel-whole-set',0,0),('reactivate-first',1,0),('rollback-native',0,0),('unobserved-rollback',0,0)]:
  found=[x for x in journals['compiled']if x['step']==label];assert found and all(int(x['active_version'])==state and int(x['result'])==result for x in found),label
 exports={(int(x['version']),x['function']):int(x['address'])for x in rows(folders['compiled']/'exports.csv.gz')};code=[]
 for row in rows(folders['compiled']/'entry-code.csv.gz'):
  version=int(row['version']);name=row['function'];raw=int(row['first']).to_bytes(8,'little')+int(row['second']).to_bytes(8,'little');assert row['rc']=='0'
  target=exports[version,name]
  if row['kind']=='native':assert raw[0]==0xe9 and int(row['address'])+5+int.from_bytes(raw[1:5],'little',signed=True)==target
  else:assert int(row['address'])==target and raw[:12]==bytes.fromhex('f30f1efa0f1f4400000f1f00')
  code.append(dict(version=version,function=name,kind=row['kind'],address=row['address'],bytes=raw.hex(),actual_jit_target=target,matched=True))
 assert len(code)==len(accepted)*4
 abi_by_name={x['function']:x for x in abi['functions']};site_refusals={x['function']:x['status']for x in sites['refused']}
 bindings=[]
 for name in sorted(originals):
  reason='active'if name in accepted else abi_by_name[name]['status']if abi_by_name[name]['status']!='compatible'else site_refusals.get(name,'cold_abi_contract')
  bindings.append(dict(function=name,admitted=True,register_abi=abi_by_name[name]['status'],entry_status=reason,active_together=name in accepted,first_observed=counters['compiled'].get((name,1,0),{}).get('entries',0)>0 or any(k[0]==name and k[1]==1 and v['entries']for k,v in counters['compiled'].items()),second_observed=any(k[0]==name and k[1]==2 and v['entries']for k,v in counters['compiled'].items())))
 costs=[]
 for name in sorted(originals):
  native=timings['native'].get((name,0),[])
  for version in [1,2]:
   compiled=timings['compiled'].get((name,version),[]);native_median=median(native);compiled_median=median(compiled)
   stats={field:sum(v[field]for k,v in counters['compiled'].items()if k[0]==name and k[1]==version)for field in ['entries','exits','total','unpaired','migrated','switched','entry_lost','omitted','recorded','record_omitted']}
   costs.append(dict(function=name,version=version,active=name in accepted,native_samples=len(native),native_median_ns=native_median,native_p99_ns=quantile(native,.99),compiled_samples=len(compiled),compiled_median_ns=compiled_median,compiled_p99_ns=quantile(compiled,.99),median_difference_ns=compiled_median-native_median if native and compiled else '',**stats))
 differences=[];examples=[];unique_common=set();failed_functions=set();case_comparisons=0
 for (name,version),compiled in sorted(events['compiled'].items()):
  native=events['native'].get((name,0),{});common=set(native)&set(compiled);bad=0;native_times=[];compiled_times=[]
  for arguments in sorted(common):
   nr={r for r,t in native[arguments]};cr={r for r,t in compiled[arguments]};ok=len(nr)==len(cr)==1 and nr==cr
   bad+=not ok;case_comparisons+=1;unique_common.add((name,arguments));native_times.extend(t for r,t in native[arguments]);compiled_times.extend(t for r,t in compiled[arguments])
   if len(examples)<1000:examples.append(dict(function=name,version=version,input_bits=';'.join(map(str,arguments)),native_result=';'.join(map(str,sorted(nr))),compiled_result=';'.join(map(str,sorted(cr))),match=ok,native_calls=len(native[arguments]),compiled_calls=len(compiled[arguments])))
  if bad:failed_functions.add(name)
  differences.append(dict(function=name,version=version,native_distinct_inputs=len(native),compiled_distinct_inputs=len(compiled),common_inputs=len(common),failed_inputs=bad,native_only=len(set(native)-set(compiled)),compiled_only=len(set(compiled)-set(native)),common_native_median_ns=median(native_times),common_compiled_median_ns=median(compiled_times),kind='scalar_return'if metadata[name]['result_bits']else'void_no_memory_effect',scope='observed_same_input_cases'))
 observed={k[0]for k,v in counters['compiled'].items()if v['entries']};observed_versions={version:len({name for (name,v,cpu),values in counters['compiled'].items()if v==version and values['entries']})for version in [1,2]};checked={x['function']for x in differences if x['common_inputs']}
 support={row['support_globals_checked']for row in admissions};assert len(support)==1
 counts=dict(selected_originals=len(originals),originals_loaded_together=len(originals),support_globals_checked=support.pop(),register_abi_compatible=abi['compatible'],live_trace_candidates=capacity,functions_active_together=len(accepted),compiled_functions_observed=len(observed),first_version_functions_observed=observed_versions[1],second_version_functions_observed=observed_versions[2],differential_functions_checked=len(checked),differential_functions_failed=len(failed_functions),unique_same_input_cases=len(unique_common),versioned_case_comparisons=case_comparisons,active_functions_without_differential=len(accepted-checked),native_timing_samples=sum(map(len,timings['native'].values())),compiled_timing_samples=sum(map(len,timings['compiled'].values())),direct_entry_checks=len(code)//2,unobserved_jit_prefix_checks=len(code)//2,busybox_failure_group_rollback=True,verifier_limit=1000000,write_declarations=len(list(csv.DictReader(io.StringIO(read(a.raw/'entry-inputs/fields.tsv.gz')),delimiter='\t'))))
 save('counts',(dict(metric=k,value=v)for k,v in counts.items()));save('bindings',bindings);save('per-call',costs);save('differential',differences);save('differential-cases',examples);save('entry-code',code);save('admission',admissions);save('workloads',workloads)
 save('sampling',(dict(arm=arm,function=name,version=version,cpu=cpu,**values)for arm in ['native','compiled']for (name,version,cpu),values in sorted(counters[arm].items())))
 # These are the actual cold options prepared for each load, separate from
 # the compiler's input declarations. Older reports did not capture them.
 bound=[]
 for arm in ['compiled','failure']:
  folder=folders[arm];path=folder/'field-authority.csv.gz'
  if not path.exists():continue
  prepared=re.findall(r'field-authority rc=0 functions=(\d+) records=(\d+)',read(folder/'controller.log.gz'))
  actual=list(csv.reader(io.StringIO(read(path))));offset=0
  assert len(prepared)==2
  exported=rows(folder/'exports.csv.gz')
  for version,(functions,count)in enumerate(prepared,1):
   names=[row['function']for row in exported if int(row['version'])==version]
   count=int(count);assert len(names)==int(functions)
   batch=actual[offset:offset+count];assert len(batch)==count;offset+=count
   for owner,btf_id,field_offset,size in batch:
    bound.append(dict(arm=arm,version=version,function=names[int(owner)],func_info_idx=owner,btf_id=btf_id,offset=field_offset,size=size))
  assert offset==len(actual)
 save('bound-authority',bound)
 save('journal',(dict(arm=arm,**row)for arm in ['compiled','failure']for row in journals[arm]))
 save('identity',(dict(artifact=k,**v)for k,v in identity['artifacts'].items()))
 print(json.dumps(counts,indent=2),flush=True)
 if failed_functions:raise SystemExit(3)
if __name__=='__main__':main()
