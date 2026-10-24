#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import csv,gzip,json,collections
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
RAW=ROOT/'results/p-record-access-20261021'
def read(path):return json.loads(path.read_text())
def main():
 rows=[]
 def add(kind,name,before='',after='',detail='',path=RAW):
  delta=after-before if type(before)is int and type(after)is int else ''
  rows.append([kind,name,before,after,delta,detail,str(path.relative_to(ROOT))])
 summary=read(RAW/'measurement-summary.json');metrics=summary['metrics'];states={a:read(RAW/(a+'-image-state.json'))for a in ['before','after']};by={a:{x['function']:x for x in s}for a,s in states.items()}
 for name in ['closure_complete','named']:
  add('whole_image',name,metrics['before'][name],metrics['after'][name])
  add('baseline_refresh',name,metrics['retained'][name],metrics['before'][name])
 for arm in ['before','after']:
  add('whole_image_'+arm,'compiled','',sum(bool(x.get('compiled'))for x in states[arm]))
  counts=collections.Counter((x.get('load_verifier_message')or x.get('verifier_message')or'')for x in states[arm]if not x.get('admitted'))
  for label,needle in [('typed_pointer_call','expected=ptr_, trusted_ptr_, rcu_ptr_'),('scalar_memory_access',"invalid mem access 'scalar'"),('jump_complexity','8193 jumps is too complex'),('read_only_write','cannot write into rdonly_untrusted_mem')]:add('frontier_'+arm,label,'',sum(n for m,n in counts.items()if needle in m))
 add('whole_image','original_functions',20965,20965)
 for name in ['roots','candidates','program_loads','closed_program_loads']:add('matched_relink',name,metrics['before'][name],metrics['after'][name])
 for label in ['gains','losses']:add('complete_closures',label,'',len(summary[label]),'; '.join(summary[label]))
 verdicts={a:{x['function']:x for x in read(RAW/a/'verdicts.json')}for a in ['before','after']}
 message=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('compiler_message')or''
 for name,b in verdicts['before'].items():
  a=verdicts['after'][name];add('root_verdict',name,b.get('rc',b['verification']),a.get('rc',a['verification']),message(b)+' -> '+message(a),RAW/'after/verdicts.json')
 changes=read(RAW/'source-comparison.json');assert len(changes)==173
 for x in changes:
  assert x['before_retained_identical'] and x['before_object_retained_identical'],x['function']
  add('paired_compilation',x['function'],x['before_stage'],x['stage'],json.dumps(x,sort_keys=True),RAW/'source-comparison.json')
 plan=read(RAW/'plan.json')
 for name in ['source_recompilations','changed_units','selected','closed','abi_changed_bodies','before_stale','before_metadata_stale']:
  value=plan[name];add('source',name,'',len(value)if isinstance(value,list)else value,path=RAW/'plan.json')
 for name in ['acpi_resource_to_address64']:
  add('remaining_closure_barrier',name,int(by['before'][name]['admitted']),int(by['after'][name]['admitted']),'Retained independent global-body rejection. Its unchanged body runs privately inside two admitted programs; caller-state admission is not credited as independent admission.',RAW/'after-image-state.json')
 preview=read(RAW/'read-role-preview/measurement-summary.json');add('diagnostic','read_role_recovery_alone',preview['metrics']['before']['closure_complete'],preview['metrics']['after']['closure_complete'],'Read-only role recovery alone changes four units but reaches the generated-packet contract barrier.',RAW/'read-role-preview')
 controls=read(RAW/'controls-final/summary.json');packet=read(RAW/'packet-controls-independent/summary.json');assert controls['controls']==38 and packet['controls']==16
 assert 'cases=15 executable_ir_unchanged=1 idempotent=1'in(RAW/'core-read-controls.log').read_text()
 for folder in ['controls-final','packet-controls-independent']:
  for name,value in read(RAW/folder/'summary.json').items():add('controls',folder+':'+name,'',value,path=RAW/folder/'summary.json')
 add('controls','existing_scalar_read_contracts','',15,'Executable IR unchanged and idempotence checked',RAW/'core-read-controls.log');add('controls','focused_total','',69)
 graphs=[]
 for summary_name,folder,prefix in [('graph-summary.json','graphs','graph-'),('memory-graph-summary.json','memory-graphs','memory-graph-'),('null-graph-summary.json','graphs','null-graph-')]:
  for x in read(RAW/summary_name):
   graphs.append(x);label=x['function'];out=RAW/folder/label
   add('KVM_observation',label+':'+x['mode']+':'+x['arm'],'',x['cases'],json.dumps(x,sort_keys=True),RAW/(prefix+x['mode'])/'verdicts.json')
   assert x['object_bytes']==140
   if x['arm']=='after':assert x['rc']==0
   for member in(out/'members').read_text().splitlines():
    if member=='packet':continue
    bank=RAW/x['arm']/'units'/(str(by[x['arm']][member]['id'])+'.bc.gz');executed=out/(x['arm']+'-executed-'+member+'.bc.gz');assert gzip.decompress(bank.read_bytes())==gzip.decompress(executed.read_bytes()),(label,member)
 cases=sum(x['cases']for x in graphs);assert cases==12681,cases
 add('native_oracle','matched_cases','',cases,'Original canonical functions run separately in Linux KVM on identical requests. Returns and all 140 private bytes match, with declared private pointer slots normalized.')
 for folder,names in [('graphs','fixture-names.json'),('memory-graphs','memory-fixture-names.json'),('graphs','null-fixture-names.json')]:
  for label in read(RAW/names):
   out=RAW/folder/label;count=len((out/'requests').read_text().splitlines());add('KVM_inputs',label,'',count,'16/32/64-bit descriptors, producer/consumer, memory/IO/bus/default kinds, cache modes, width/wrap boundaries and three fill pairs; NULL-source fixture has nine cases.',out/'schema.json')
   for member in(out/'members').read_text().splitlines():
    if member=='packet':continue
    p=out/('native-unchanged-'+member+'.log');assert p.exists() and not p.read_text().strip(),p
   add('native_oracle_unchanged_bodies',label,'',len((out/'members').read_text().splitlines())-1,path=out)
 audit=read(RAW/'receipt-audit.json');assert sum(x['fresh_loads']for x in audit.values())==29
 for arm,x in audit.items():
  assert not x['missing'];add('receipt_audit',arm,x['fresh_loads'],x['complete_receipts'],'Numeric verdict, verifier log and libbpf log triplets',RAW/'receipt-audit.json')
 add('retained_artifacts','fixture_inputs','',sum(read(RAW/'retained-artifacts.json').values()),'Original IR, native executable, caller IR, linked units and executed ELF retained under results',RAW/'retained-artifacts.json')
 for arm,name in [('before','readonly_memory-before.log'),('after','readonly_memory-final.log')]:
  log=(RAW/name).read_text();assert "first['call_parameters'] == 22"in log and "'call_parameters': 25"in log
  add('existing_test_failure',arm,'',1,'Existing readonly-memory suite expects 22 changes but both compilers report 25. Focused semantic controls above pass; this broader suite is not claimed as passing.',RAW/name)
 add('diagnostic','existing_const_write_expectation','',1,'A scratch copy removing only that counter reaches an existing const_write tag expectation in the baseline. The original tracked test was restored; no test deletion is delivered.',RAW/'readonly-memory-before-verified.log')
 add('diagnostic','snapshot_symlink','',1,'Stopped an initial snapshot copy that followed the kernel symlink; the rebuilt snapshot preserves symlinks. No experiment used that partial copy.',RAW/'snapshot-diagnostic.txt')
 add('diagnostic','annotation_array','',1,'An initial control cast tuple annotations as DINodes and aborted. Final controls inspect raw operands and parse a fresh module per case.',RAW/'packet-controls/before-control.log')
 add('identity','compiler','','LLVM 18.1.3','C++ compiler passes and normal LLVM linking; no function-name rules or replacements')
 add('identity','coverage_kernel','','canonical Linux 7.1.8+','Retains MAX_SUBPROGS=2048 versus upstream 256 and existing ABI gaps; configured coverage is not upstream-stock admission')
 add('identity','execution_kernel','','strict-L1 entry-site image','Original native functions run separately; canonical graph checks are load-only because TEST_RUN is unavailable (-524)')
 add('publication','index_lock','',2360920,'Existing index lock preserved; scoped commit and push remain queued')
 with (OUT/'comparison.csv').open('w',newline='')as f:
  writer=csv.writer(f);writer.writerow(['kind','name','before','after','delta','detail','raw_path']);writer.writerows(rows)
 assert(OUT/'comparison.csv').stat().st_size<=1024*1024
 print({'rows':len(rows),'cases':cases,'named_gain':metrics['after']['named']-metrics['before']['named'],'closure_gain':metrics['after']['closure_complete']-metrics['before']['closure_complete']})
if __name__=='__main__':main()
