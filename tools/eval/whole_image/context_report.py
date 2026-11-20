"""Summarize actual host entry refusals and separately attributed KVM body loads."""
from pathlib import Path
from collections import Counter
import argparse
import csv,gzip,json,re,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('paths',nargs='*',type=Path,metavar='PATH',
                     help='optional RAW OUT pair; otherwise use the historical saved state')
 args=parser.parse_args()
 if len(args.paths)==2:raw,out=args.paths;state=None
 else:
  state=json.loads((ROOT/'.build/wk-whole-kernel/context-readmission-current.json').read_text());raw=Path(state['raw']);out=Path(state['out'])
 prepared=list(csv.DictReader((out/'preparation.csv').open()))
 verified=json.loads(gzip.decompress((raw/'body-admission-3/verified.json.gz').read_bytes()));by_name={r['function']:r for r in verified}
 records=[];subprograms=[];classes=Counter();body_classes=Counter();callees=Counter()
 for row in prepared:
  name=row['function'];body=by_name.get(name);verdict=body['verdict']if body else{}
  cause=(('entry: ' if row['stage']=='emit' else row['stage']+': ')+row.get('reason','unrecorded'))
  classes[cause]+=1
  if body and verdict['rc']:
   body_cause=verdict.get('load_verifier_class')or verdict.get('verifier_class')or'unknown'
   body_classes[body_cause]+=1
   message=verdict.get('load_verifier_message')or verdict.get('verifier_message','')
   match=re.search(r'calling kernel function (\S+) is not allowed',message)
   if match:callees[match[1]]+=1
  records.append(dict(function=name,compiled=int(body is not None),own_body_admitted=int(verdict.get('own_body_verdict')=='admitted'),complete_object_admitted=int(bool(body)and verdict['rc']==0),
                      own_body_verdict=verdict.get('own_body_verdict','not compiled for KVM'),first_entry_cause=cause,
                      host_stage=row['stage'],host_reason=row['reason'],load_cause=verdict.get('load_verifier_class',''),load_instruction=verdict.get('load_verifier_instruction',''),
                      load_message=verdict.get('load_verifier_message',''),failed_subprogram=verdict.get('failed_subprogram',''),closure_complete='not established',linked=0))
  if body:
   symbol_file=raw/'body-symbols'/(str(body['id'])+'.json.gz')
   if symbol_file.exists():symbols=json.loads(gzip.decompress(symbol_file.read_bytes()))
   else:
    symbols=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--symbols',body['object']]))
    symbol_file.parent.mkdir(exist_ok=True);symbol_file.write_bytes(gzip.compress(json.dumps(symbols).encode(),mtime=0))
   named={r['function']:r for r in verdict.get('subprogram_verdicts',[])}
   for wrapped in symbols[0]['Symbols']:
    symbol=wrapped['Symbol']
    if symbol['Type']['Value']!=2 or not symbol['Size']:continue
    function=symbol['Name']['Name'];observed=named.get(function,{})
    subprograms.append(dict(root=name,function=function,symbol_bytes=symbol['Size'],global_subprogram=int(symbol['Binding']['Value']==1),
                           verdict=observed.get('verdict','entry fixture only'if function=='__wk_load_component'else'not independently attributed'),
                           instruction=observed.get('instruction',''),message=observed.get('message',''),complete_object_admitted=int(verdict['rc']==0)))
 table(out,'functions',records)
 # Named global-body verdicts and helper refusals are independent records.
 fields=list(dict.fromkeys(k for r in subprograms for k in r))
 table(out,'per-subprogram',[{k:r.get(k,'')for k in fields}for r in subprograms],fields)
 zeros=['assembly: inline asm','codegen: unimplemented opcode','dependency not compiled']
 table(out,'entry-classes',[dict(cause=k,functions=classes[k],owner='P/RT'if k.startswith('entry:')else'U/P',scope='actual host preparation first stop; no body-verifier inference')for k in sorted(set(classes)|set(zeros),key=lambda k:(-classes[k],k))])
 table(out,'body-classes',[dict(cause=k,functions=n,owner='P/RT',scope='actual complete-object KVM first stop')for k,n in body_classes.most_common()])
 table(out,'native-callee-blockers',[dict(callee=k,functions_blocked=n,scope='actual native-call permission first stops; later stops censored')for k,n in callees.most_common()])
 counts=dict(selected_historical_names=len(prepared),host_context_refusals=sum(r['stage']=='emit' for r in prepared),
  host_storage_layout_refusals=sum(r['stage']=='storage' for r in prepared),compiled_bodies=sum(r['compiled'] for r in records),
  own_body_admitted=sum(r['own_body_admitted']for r in records),complete_objects_admitted=sum(r['complete_object_admitted']for r in records),
  own_positive_helper_refused=sum(r['own_body_admitted']and not r['complete_object_admitted']for r in records),
  successful_KVM_guests=state.get('successful_KVM_guests') if state is not None else None,
  QEMU_attempts=None,pre_guest_source_failure=None,new_links=0,new_witnesses=0,emitted_closure_established=None)
 table(out,'counts',[counts])
 (out/'analysis.md').write_text('Saved context preparation and body-load observations.\n\n'+
  f"{counts['selected_historical_names']} preparation records; {counts['compiled_bodies']} recorded compiled bodies; "+
  f"{counts['own_body_admitted']} saved own-body admissions; {counts['complete_objects_admitted']} complete-object admissions.\n\n"+
  'Source and entry diagnostics stay in their recorded rows. Missing body receipts remain unobserved; this reader performs no new compilation, guest run, publication or closure proof.\n')
 print(json.dumps(counts),flush=True)
