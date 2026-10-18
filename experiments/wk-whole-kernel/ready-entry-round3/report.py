#!/usr/bin/env python3
"""Separate actual body checks, load refusals and cold-entry obligations."""
from pathlib import Path
from collections import Counter
import argparse,csv,gzip,io,json,re,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from verifier_diagnostics import verifier_failure,classify
from report import cause as normalized_cause
def rows(path):
 data=path.read_bytes();return list(csv.DictReader(io.StringIO((gzip.decompress(data)if path.suffix=='.gz'else data).decode())))
def write(out,name,data,columns=None):
 with(out/(name+'.csv')).open('w')as f:
  q=csv.DictWriter(f,fieldnames=columns or list(data[0]),lineterminator='\n');q.writeheader();q.writerows(data)
 assert(out/(name+'.csv')).stat().st_size<=1000000

def cold_stop(row):
 d=json.loads(row['diagnostic']);deps=[x for r in d.get('refused',[])for x in r.get('dependencies',[])]
 if row['stage']=='native-boundary'and d.get('host_stop')=='native inline template target differs from source module':
  return 'native-boundary: native inline template target differs from source module','P'
 if row['reason']=='native-entry: replacement_result_not_scalar_or_void':
  return 'native_entry: replacement result ABI is not scalar or void','P/RT'
 if row['stage']=='native-text-variants'and d.get('accepted')is False and d.get('refusal')=='constant_source_has_unresolved_native_text_variants':
  return 'native_text: unresolved runtime text variants','P'
 if deps:
  status=deps[0]['status'];return 'native_entry: '+status,'U'if status=='poison_control'else'P/RT'
 if row['reason'].startswith('native-entry: emitted_native_contract_argument_'):return 'native_entry: argument contract unavailable','P/V'
 if row['reason']=='native-entry: no_entry_trace_site':return 'native_entry: no entry trace site','RT'
 raise ValueError('unattributed cold refusal: '+row['function']+':'+row['reason'])

def load_stop(name,text,accepted):
 processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert processed and int(processed[2])==1000000
 safe=re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text)
 checked=re.findall(r'Validating (.*?)\(\) func#\d+\.\.\.',text);body=checked[-1]if checked else''
 pcs=re.findall(r'^\s*(\d+): \([0-9a-f]{2}\) ',text,re.M);pc=pcs[-1]if pcs else''
 own='admitted'if accepted or name in [x[1]for x in safe]else'rejected'if body==name else'not checked'
 cause=owner=''
 if not accepted:
  if 'replacement requires a scalar or void result'in text:cause,owner='native_entry: replacement result ABI is not scalar or void','P/RT';pc=''
  elif 'Attaching tracing programs to function'in text:cause,owner='attachment: native function refuses tracing replacement','RT/P';pc=''
  elif 'Attaching fexit/fsession/fmod_ret to __noreturn function'in text:cause,owner='attachment: noreturn native function refuses tracing replacement','RT/P';pc=''
  elif 'reference type('in text and 'size cannot be determined'in text:cause,owner='btf_prototype: reference size unknown','V'
  elif 'must point to scalar, or struct with scalar'in text:cause,owner='btf_prototype: native argument pointee restriction','V'
  elif 'math between mem pointer and register with unbounded min value is not allowed'in text:cause,owner='pointer_provenance: memory pointer minus unbounded scalar','V'
  else:
   message,actual_pc=verifier_failure(text);category=classify(message)
   cause=normalized_cause(dict(compiled=True,verification='rejected',compiler_stage='',verifier_class=category,verifier_message=message))
   owner={'koperation_registration':'P','native_catalog':'P','program_context':'P/RT/U','pointer_provenance':'U/V','memory_bounds':'U/V','offset_bounds':'U/V','verifier_limit':'U/V','btf_metadata':'U/V'}.get(category,'WK triage')
   pc=str(actual_pc)if actual_pc is not None else''
 return dict(own=own,cause=cause,owner=owner,instruction=pc if not accepted else'',processed=int(processed[1]),limit=int(processed[2]),stop_subprogram=body),safe

def report(raw,out):
 raw=raw.resolve();scope=raw.relative_to(ROOT)
 out.mkdir(parents=True,exist_ok=True);candidates={r['function']:r for r in rows(HERE/'candidates.csv')};prepared=rows(HERE/'preparation.csv');offered={r['function']for r in rows(HERE/'runtime-selection.csv')if r['offered']=='True'}
 linked={r['function']for r in rows(HERE/'live/functions.csv')}if offered or (HERE/'live/functions.csv').exists()else set();loads=[];subprograms=[];first=[];refusals=[];byname={}
 filtered=raw/'runtime/runtime-refusals.json.gz'
 withheld={r['function']:r for r in json.loads(gzip.decompress(filtered.read_bytes()))}if filtered.exists()else{}
 assert set(withheld)<=offered
 for arm in ['compiled','failure']:
  actual={r['function']:r for r in rows(raw/'runtime'/arm/'functions.csv.gz')}if offered else {};assert set(actual)==offered-set(withheld)
  for name,r in actual.items():
   for copy in ['first','second']:
    text=gzip.decompress((raw/'runtime'/arm/(name+'-'+copy+'.verifier.gz')).read_bytes()).decode();accepted=r['load_'+copy]=='0';stop,safe=load_stop(name,text,accepted)
    record=dict(function=name,arm=arm,copy=copy,source_compiled=1,source_own_admitted=1,entry_own_verdict=stop['own'],complete_entry_load_admitted=accepted,all_eBPF_closure_complete='unestablished',linked=name in linked,cause=stop['cause'],owner=stop['owner'],instruction=stop['instruction'],processed=stop['processed'],limit=stop['limit'],stop_subprogram=stop['stop_subprogram'],source_scope=str(scope/'runtime'/arm),raw=str(scope/'runtime'/arm/(name+'-'+copy+'.verifier.gz')));loads.append(record)
    if arm=='compiled'and copy=='first':
     byname[name]=record
     subprograms.append(dict(function=name,body=name,verdict=stop['own'],basis='complete real-body load admitted'if accepted else'explicit safe-body verifier message'if stop['own']=='admitted'else'explicit rejected root check'if stop['own']=='rejected'else'no independent root check before load refusal',instruction=stop['instruction']if stop['own']=='rejected'else''))
     for _,body in safe:
      if body!=name:subprograms.append(dict(function=name,body=body,verdict='admitted',basis='explicit safe-body verifier message',instruction=''))
     if not accepted:refusals.append(dict(function=name,stage='actual entry load',cause=stop['cause'],owner=stop['owner'],instruction=stop['instruction'],processed=stop['processed'],stop_subprogram=stop['stop_subprogram'],source_scope=str(scope/'runtime'/arm)))
 for r in prepared:
  n=r['function'];p=candidates[n];record=byname.get(n)
  if n in withheld:
   first.append(dict(function=n,stage='prior actual execution; exact object withheld',cause='runtime: recorded JIT execution fault',owner='U/V',instruction='',diagnostic=json.dumps(withheld[n])))
  elif r['status']!='emitted':
   cause,owner=cold_stop(r);first.append(dict(function=n,stage='cold preparation',cause=cause,owner=owner,instruction='',diagnostic=r['diagnostic']or r['reason']))
  elif n in byname and not record['complete_entry_load_admitted']:
   first.append(dict(function=n,stage='actual entry load',cause=record['cause'],owner=record['owner'],instruction=record['instruction'],diagnostic='see actual copy/arm load logs'))
 for r in first:
  if r['stage']in ['cold preparation','prior actual execution; exact object withheld']:refusals.append(dict(function=r['function'],stage=r['stage'],cause=r['cause'],owner=r['owner'],instruction='',processed='',stop_subprogram='',source_scope=str(scope/'prepare'if r['stage']=='cold preparation'else scope/'runtime')))
 per_function=[]
 for r in prepared:
  n=r['function'];p=candidates[n];b=byname.get(n);stop=next((x for x in first if x['function']==n),{})
  per_function.append(dict(function=n,source=p['source'],scheduler=p['source'].startswith('kernel-src/kernel/sched/'),canonical_BusyBox=p['BusyBox'],source_compiled=1,source_own_admitted=1,source_complete_load_admitted=1,entry_emitted=r['status']=='emitted',entry_own_verdict=b['entry_own_verdict']if b else'not measured',complete_entry_load_verdict=('admitted'if b['complete_entry_load_admitted']else'rejected')if b else'not loaded',all_eBPF_closure_complete='unestablished',linked=n in linked,cause=stop.get('cause',''),instruction=stop.get('instruction','')))
 counts=Counter(r['cause']for r in first);owners={r['cause']:r['owner']for r in first};classes=[dict(cause=c,functions=n,owner=owners[c])for c,n in sorted(counts.items(),key=lambda x:(-x[1],x[0]))];classes.extend(dict(cause=c,functions=0,owner=o)for c,o in [('assembly: inline asm','P'),('codegen: unimplemented opcode','U'),('dependency not compiled','P/U/V/SC')])
 old={r['function']for r in rows(raw/'prior-linked-functions.csv.gz')}
 prior={r['function']:r for r in rows(ROOT/'docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/first-stop-functions.csv')};bb=[]
 for n,p in candidates.items():
  if p['BusyBox']=='True':
   r=next((r for r in first if r['function']==n),None)
   current=r['cause']if r else'admitted'if n in byname and byname[n]['complete_entry_load_admitted']else'not measured'
   prev=prior.get(n,{});bb.append(dict(function=n,previous_cause=prev.get('current_cause',''),previous_instruction=prev.get('current_instruction',''),current_entry_cause=current,current_entry_instruction=r['instruction']if r else'',newly_admitted=0,advanced=0,regressed=0,comparable_verifier_stages=False,scope='source verifier and cold entry stages differ; no full BusyBox remeasurement'))
 tables={'runtime-loads':loads,'per-subprogram':subprograms,'per-function':per_function,'first-stops':first,'classes':classes,'runtime-refusals':refusals,'busybox-first-stop-delta':bb,'headline-delta':[dict(function=n,new_vs_captured_union=n not in old,scheduler=candidates[n]['source'].startswith('kernel-src/kernel/sched/'),canonical_BusyBox_member=candidates[n]['BusyBox']=='True',source_run=str(scope))for n in sorted(linked)],'blocking-callees':[dict(callee='<none observed uncompiled>',functions_blocked=0,scope='actual source-admitted cold/load cut; native/ABI/attachment obligations are separate')]}
 # A valid scope can contain no canonical BusyBox paths. Keep its schema
 # and zero rows; do not insert a fabricated measurement.
 empty_columns={'runtime-loads':['function','arm','copy','source_compiled','source_own_admitted','entry_own_verdict','complete_entry_load_admitted','all_eBPF_closure_complete','linked','cause','owner','instruction','processed','limit','stop_subprogram','source_scope','raw'],'per-subprogram':['function','body','verdict','basis','instruction'],'headline-delta':['function','new_vs_captured_union','scheduler','canonical_BusyBox_member','source_run'],'busybox-first-stop-delta':['function','previous_cause','previous_instruction','current_entry_cause','current_entry_instruction','newly_admitted','advanced','regressed','comparable_verifier_stages','scope']}
 for n,data in tables.items():write(out,n,data,empty_columns.get(n)if not data else None)
 (raw/'per-function.csv.gz').write_bytes(gzip.compress((out/'per-function.csv').read_bytes(),mtime=0))
 return dict(selected=len(prepared),emitted=len(offered),offered=len(offered)-len(withheld),runtime_withheld=len(withheld),entry_own=Counter(r['entry_own_verdict']for r in byname.values()),complete_entry_loads=sum(r['complete_entry_load_admitted']for r in byname.values()),linked=len(linked),new_vs_captured_union=len(linked-old),KVM_boots=3 if offered else 0,load_logs=len(loads),all_eBPF_closure_complete='unestablished')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))
if __name__=='__main__':main()
