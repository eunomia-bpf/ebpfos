#!/usr/bin/env python3
"""Read every actual entry attempt, including the failed borrowed-driver arm."""
from pathlib import Path
from collections import Counter
import csv,gzip,importlib.util,io,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from verifier_diagnostics import verifier_failure

def rows(p):
 data=p.read_bytes();return list(csv.DictReader(io.StringIO((gzip.decompress(data)if p.suffix=='.gz'else data).decode())))
def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def report(raw):
 entry=raw/'entry';prepared=rows(HERE/'entry-preparation.csv');linked={r['function']for r in rows(HERE/'live/functions.csv')}
 # Use the same checked byte/rollback/workload receipts as the headline reader.
 spec=importlib.util.spec_from_file_location('entry_coverage',HERE.parent/'linked_coverage.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
 _,checks=reader.checked_cohort(HERE/'live');assert checks['functions']==len(linked)
 loads=[];arms=[];final={}
 for attempt in ['runtime-before-driver','runtime']:
  for arm in ['native','compiled','failure']:
   directory=entry/attempt/arm
   if not directory.exists():continue
   summary=json.loads(gzip.decompress((directory/'summary.json.gz').read_bytes()))
   arms.append(dict(attempt=attempt,arm=arm,**summary))
   if arm=='native':continue
   for r in rows(directory/'functions.csv.gz'):
    for copy in ['first','second']:
     path=directory/(r['function']+'-'+copy+'.verifier.gz');text=gzip.decompress(path.read_bytes()).decode()
     accepted=r['load_'+copy]=='0';message,pc=verifier_failure(text)if not accepted else('',None)
     own='admitted'if accepted else'not checked'
     if not accepted:
      assert 'sleepable global function' in text or 'Caller passes invalid args into func#'in text,(path,message)
      cause='program context: sleepable global in non-sleepable entry'if 'sleepable global function'in text else'caller contract: map pointer supplied for user address'
     else:cause='admitted'
     row=dict(attempt=attempt,arm=arm,copy=copy,function=r['function'],entry_own_verdict=own,complete_entry_load_admitted=accepted,cause=cause,instruction=pc,message=message,raw=str(path.relative_to(ROOT)))
     loads.append(row)
     if attempt=='runtime'and arm=='compiled'and copy=='first':final[r['function']]=row
 table('entry-arms',arms);table('entry-loads',loads)
 stops=[]
 for r in prepared:
  n=r['function'];d=json.loads(r['diagnostic']);cause=owner=''
  if r['status']=='emitted':
   if n not in linked:cause,owner=final[n]['cause'],'RT/U'
  elif r['reason']=='native-entry: no_entry_trace_site':cause,owner='native entry: no entry trace site','RT'
  elif r['reason']=='native-entry: emitted_native_contract_result':cause,owner='native entry: result contract unavailable','P/RT'
  elif r['stage']=='native-text-variants':
   assert d['refusal']=='constant_source_has_unresolved_native_text_variants'
   cause,owner='native text: unresolved runtime variants','P'
  else:
   deps=[x for f in d.get('refused',[])for x in f.get('dependencies',[])]
   assert deps and all(x['reason']=='native_entry_abi'and x['status']=='logical_argument_layout'for x in deps),r
   cause,owner='native entry: logical argument layout','P/RT'
  stops.append(dict(function=n,source_own_admitted=1,source_complete_load_admitted=1,entry_emitted=r['status']=='emitted',entry_own_verdict=final[n]['entry_own_verdict']if n in final else'not measured',linked_in_place=n in linked,all_eBPF_closure_complete='unestablished',cause=cause,owner=owner,diagnostic=r['diagnostic']))
 table('entry-first-stops',stops)
 counts=Counter(r['cause']for r in stops if r['cause']);owners={r['cause']:r['owner']for r in stops}
 classes=[dict(cause=c,functions=n,owner=owners[c])for c,n in sorted(counts.items(),key=lambda x:(-x[1],x[0]))]
 classes.extend(dict(cause=c,functions=0,owner=o)for c,o in [('inline assembly','P'),('unimplemented opcode','U'),('dependency not compiled','P/U/V/SC')]);table('entry-classes',classes)
 old={r['function']for r in rows(entry/'prior-linked-functions.csv.gz')}
 bb={r['function']for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
 table('entry-headline-delta',[dict(function=n,new_vs_captured_union=n not in old,canonical_BusyBox_member=n in bb,source_run=str(raw.relative_to(ROOT)))for n in sorted(linked)])
 assert len(loads)==48 and len(final)==8 and len(stops)==26 and len(linked)==3
 values=dict(actual_KVM_boots=len(arms),initial_failed_entry_boots=2,final_successful_entry_boots=3,actual_entry_verifier_logs=len(loads),offered=26,entry_emitted=8,entry_own_admitted=3,entry_context_refused=5,cold_refused=18,linked=len(linked),new_vs_captured_union=len(linked-old),new_BusyBox_links=len(linked&bb),positive_compiled_witnesses=0,**{k:v for k,v in checks.items()if k!='functions'})
 table('entry-readback',[dict(check=k,value=v)for k,v in values.items()]);print(json.dumps(values))

if __name__=='__main__':
 state=json.loads((ROOT/'.build/wk-whole-kernel/caller-input-current.json').read_text());report(Path(state['raw']))
