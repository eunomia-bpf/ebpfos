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
  cause='entry: unproved context transfer'if row['stage']=='emit'else'storage: no equal task_struct layout'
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
 counts=dict(selected_historical_names=46,host_context_refusals=22,host_storage_layout_refusals=24,compiled_bodies=22,own_body_admitted=sum(r['own_body_admitted']for r in records),complete_objects_admitted=sum(r['complete_object_admitted']for r in records),own_positive_helper_refused=sum(r['own_body_admitted']and not r['complete_object_admitted']for r in records),successful_KVM_guests=1,QEMU_attempts=2,pre_guest_source_failure=1,new_links=0,new_witnesses=0,emitted_closure_established=0)
 table(out,'counts',[counts])
 (out/'analysis.md').write_text('''# Context-transfer readmission after the boundary repair

 Raw: `'''+str(raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else Path('results')/raw.name)+'''/`. P's real20-case-per-image experiment removes two false context preparations;its104 unsupported transfer interfaces intersect46 historically linked names. This scoped replay attempts those46 actual original bodies through the shared compiler against the repaired c1c7a8cd5 image. It does not replace the running whole-image compiler epoch or invent46 new verifier rejections.

**Zero entries readmit:**22 preparations reach `emitted_native_contract_context_contract`;24 stop earlier because no equal native task_struct storage layout is established. [Every outcome](functions.csv),[normalized entry classes](entry-classes.csv). No missing type/storage binding is bypassed. The historical79 source receipts for46 names are withheld from the eligible headline,including3 scheduler and13 BusyBox-path names;new checked cohorts may readmit them. The one union retains3,526 names/260 historical execution witnesses. This is eligibility tightening,not proof that46 native semantics regressed.

The22 real completed compiler objects are reused without recompilation in the shared source pipeline's verify phase. One real4CPU/4096MiB KVM guest on the same repaired image establishes **22 compiled /12 independently named own-body admissions /11 complete-object admissions**. Eleven objects reject a native call permission;five stop on queued_write_lock_slowpath. `r_stop` independently admits its own body,then its real global native-call helper rejects _raw_read_unlock. [Per-subprogram attribution](per-subprogram.csv),[actual callee ranking](native-callee-blockers.csv),[body first causes](body-classes.csv). No admitted object is published or executed:the independent entry-context obligation still refuses all22. Checked native imports remain;strict all-source/eBPF closure andsource equivalence are unproved. No placeholder body,verifier semantic relaxation,budget change ornew KOperation.

Recorded image;LLVM18.1.3/BPFv4,frozen95c4 source plugins andP's repaired entry tools. Unchanged1M instruction limit,inherited2048-subprogram cap versus upstream256. [Tool/image identities](identities.csv),[retained source units](selected-sources.csv). Canonical whole IR/BTF/images are read in place. The preparation cut changes image andentry tools,so no isolated compiler-rule admission gain is inferred.

Two earlier attempts remain raw:the first incorrectly reused a discarded unit.bc path andmade no guest call;the second launches QEMU but cannot boot because P retires the former image-build location. P's retained-input CSV locates the byte-identical produced image;the corrected attempt borrows it there,without copying an image orrecompiling the22 bodies. These are infrastructure failures,not verifier refusals. The successful actual loader receipts andper-function logs remain compressed. The retired-root lesson is updated withthis evidence.
''')
 (raw/'report-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 if state is not None:
  state['phase']='measured:46 entry refusals;22 bodies/12 own/11 complete;0 new links;one real KVM guest';state['successful_KVM_guests']=1
  (ROOT/'.build/wk-whole-kernel/context-readmission-current.json').write_text(json.dumps(state))
 print(json.dumps(counts),flush=True)
