#!/usr/bin/env python3
"""Keep prior own/load evidence separate from this zero-guest cold refusal cut."""
from pathlib import Path
from collections import Counter
import argparse,csv,gzip,importlib.util,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent));from verifier_diagnostics import classify
spec=importlib.util.spec_from_file_location('whole_report',HERE.parent/'report.py');core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)
def table(out,name,data):
 with(out/(name+'.csv')).open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');q.writeheader();q.writerows(data)
 assert(out/(name+'.csv')).stat().st_size<=1000000

def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);selected=json.loads(gzip.decompress((raw/'selection.json.gz').read_bytes()));prepared={r['function']:r for r in json.loads(gzip.decompress((raw/'prepare/functions.json.gz').read_bytes()))};assert len(selected)==65 and len(prepared)==55
 rows=[];bodies=[];blockers=Counter();source_files={};busy=[]
 snapshot=raw/'source-verdicts.json.gz';saved=json.loads(gzip.decompress(snapshot.read_bytes()))if snapshot.exists()else {}
 for r in selected:
  complete=r['complete_load_admitted']=='1';n=r['function'];source=Path(r['load_object']).parents[1]/'per-function.jsonl.gz'
  if n in saved:old=saved[n]
  else:
   if source not in source_files:source_files[source]={x['function']:x for x in (json.loads(l)for l in gzip.decompress((ROOT/source).read_bytes()).splitlines())}
   old=source_files[source][n];saved[n]=old
  assert old['compiled']and old['own_body_verdict']=='admitted'
  prior_message=old.get('load_verifier_message')or'';prior_pc=old.get('load_verifier_instruction','')or''
  if complete:
   p=prepared[n];assert p['status']=='native'
   if p['reason']=='native-entry: no_entry_trace_site':cause,owner='native_entry: no entry trace site','RT/SC'
   elif p['reason'].startswith('native-entry: emitted_native_contract_argument_'):cause,owner='native_entry: argument contract unavailable','P/V'
   else:raise ValueError(p)
   stage='current cold entry preparation';pc='';subprogram='';message=p['reason']
  else:
   assert n not in prepared and prior_message
   cause=core.cause(dict(compiled=True,verification='rejected',compiler_stage='',verifier_class=classify(prior_message),verifier_message=prior_message));owner='U/V';stage='previous complete-load refusal; not re-offered';pc=prior_pc;subprogram=old.get('failed_subprogram','');message=prior_message
  for c in old.get('blocking_callees',[]):blockers[c]+=1
  for b in old.get('subprogram_verdicts',[]):bodies.append(dict(original=n,function=b['function'],subprogram=b.get('subprogram',''),verdict=b['verdict'],instruction=b.get('instruction',''),message=b.get('message',''),evidence_scope='saved source census; no new guest',raw=str(source)))
  rows.append(dict(function=n,source=r['source'],BusyBox=r['BusyBox'],source_compiled=1,source_own_admitted=1,source_complete_load_admitted=int(complete),entry_own_verdict='not measured',entry_loads=0,closure_complete='unestablished',linked_in_place=0,stage=stage,cause=cause,owner=owner,instruction=pc,failed_subprogram=subprogram,message=message,new_KVM_calls=0))
  if r['BusyBox']:busy.append(dict(function=n,previous_cause=core.cause(dict(compiled=True,verification='rejected',compiler_stage='',verifier_class=classify(prior_message),verifier_message=prior_message)),previous_instruction=prior_pc,current_cause=cause,current_instruction=pc,newly_admitted=0,advanced=0,regressed=0,comparable_verifier_stages=False,scope='unchanged source full-load refusal; no new entry load'))
 if not snapshot.exists():snapshot.write_bytes(gzip.compress(json.dumps(saved).encode(),mtime=0))
 counts=Counter(r['cause']for r in rows);owners={r['cause']:r['owner']for r in rows};classes=[dict(cause=c,functions=v,owner=owners[c])for c,v in sorted(counts.items(),key=lambda x:(-x[1],x[0]))]
 classes.extend(dict(cause=c,functions=0,owner=o)for c,o in [('assembly: inline asm','P'),('codegen: unimplemented opcode','U'),('dependency not compiled','P/U/V/SC')])
 blocking=[dict(callee=c,functions_blocked=v,scope='saved source all-eBPF closure blocker; not the first load stop')for c,v in sorted(blockers.items(),key=lambda x:(-x[1],x[0]))]
 for name,data in [('per-function',rows),('classes',classes),('per-subprogram',bodies),('blocking-callees',blocking),('busybox-first-stop-delta',busy)]:table(out,name,data)
 summary=dict(selected_own_admitted=65,prior_complete_load_admitted=55,prior_own_admitted_load_refused=10,cold_prepared=55,missing_entry_site=52,argument_contract_refused=3,entry_objects_eligible=0,new_KVM_calls=0,new_entry_loads=0,new_links=0)
 table(out,'result-summary',[dict(metric=k,value=v)for k,v in summary.items()]);return summary
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();print(json.dumps(extract(a.raw,a.out)))
