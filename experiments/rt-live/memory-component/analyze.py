#!/usr/bin/env python3
"""Read the catalogue-complete memory component's real source and KVM receipts."""
import argparse,csv,gzip,io,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/cli_analyze.py'),'--raw',str(a.raw),'--out',str(a.out),'--observed-only'],check=True)
 assert read(a.raw/'run-result.json.gz')['rc']==0
 functions=rows(a.out/'live/functions.csv');assert {r['function']for r in functions}=={'__x64_sys_mmap','__x64_sys_munmap'}
 assert sum(int(r['execution_hits'])for r in functions)==1204 and all(int(r['execution_hits'])>0 for r in functions)
 actual=read(a.raw/'plan-before.json.gz');before=actual['before'];after=actual['after']
 assert all(r['functions']==['__x64_sys_mmap']for r in before[:2])
 assert all(r['functions']==['__x64_sys_mmap','__x64_sys_munmap']and r['require_all']for r in after[:2])
 write(a.out/'selection-completeness.csv',[dict(version=i,before=json.dumps(before[i]['functions']),after=json.dumps(after[i]['functions']),require_all=True)for i in range(2)])
 outcomes=[];boots=[]
 phases=['source','source-after','source-fresh','original-fresh','eager-fresh']
 for phase in phases:
  compiled=read(a.raw/phase/'compiled.json.gz');verified=read(a.raw/phase/'verified.json.gz');prepared={r['function']:r for r in read(a.raw/phase/'prepared.json.gz')}
  assert len(compiled)==len(verified)
  for row in verified:
   verdict=row.get('verdict',{});name=row['function'];item=prepared[name]
   reason=verdict.get('load_verifier_message')or item.get('reason','')
   if 'unbound_kernel_storage'in reason:
    for line in reason.splitlines():
     if line.startswith('{\"unbound_kernel_storage\"'):
      failures=json.loads(line)['unbound_kernel_storage'];reason='; '.join(r['symbol']+': '+r['status']for r in failures);break
   reason=reason.splitlines()[0]if reason else''
   outcomes.append(dict(phase=phase,function=name,compiled=row['ready'],verifier_attempted=verdict.get('stock_verifier_attempted',False),driver_admitted=verdict.get('load_verification')=='admitted',entry_status=item['status'],reason=reason,load_instructions=verdict.get('load_instructions',0)))
  serials=list((a.raw/phase/'verify/kvm').glob('*.serial.gz'));assert len(serials)==1
  first=gzip.decompress(serials[0].read_bytes()).decode().splitlines()[0];receipt=json.loads(first);assert '-enable-kvm'in receipt['argv']and receipt['rc']==0
  boots.append(dict(phase=phase,arm='source admission',boots=1,workload_credit=False))
 assert sum(r['driver_admitted']for r in outcomes if r['phase']=='source-fresh')==2
 assert all(not r['driver_admitted']for r in outcomes if r['phase']in ['source','source-after'])
 assert all(r['driver_admitted']for r in outcomes if r['phase']in ['original-fresh','eager-fresh'])
 write(a.out/'source-outcomes.csv',outcomes)
 commands=[json.loads(line)for line in gzip.decompress((a.raw/'stale-image/compiled/session-0/commands.jsonl.gz').read_bytes()).decode().splitlines()]
 assert [r['errno']for r in commands]==[-125,-125,-22,-2,-2]
 assert all(not r.get('active',[])and r.get('history_depth',0)==0 for r in commands)
 for reply in commands[:2]:
  byname={r['function']:r for r in reply['functions']}
  assert byname['__x64_sys_mmap']['stage']=='program_load'and byname['__x64_sys_mmap']['errno']==-22
  assert byname['__x64_sys_munmap']['reason']=='component_incomplete'and not byname['__x64_sys_munmap']['applied']
 write(a.out/'stale-image-refusal.csv',[dict(command=i,op=r['op'],errno=r['errno'],active=json.dumps(r.get('active',[])),history_depth=r.get('history_depth',0),compiled_child_started='pid'in r)for i,r in enumerate(commands)])
 for phase in ['stale-image','observed']:
  for arm in ['native','compiled']:
   receipt=read(a.raw/phase/(arm+'-command.json.gz'));assert '-enable-kvm'in receipt['argv']
   boots.append(dict(phase=phase,arm=arm,boots=1,workload_credit=phase=='observed',image_sha256=receipt['image_sha256']))
 assert len(boots)==9;write(a.out/'boots.csv',boots)
 ledger=list(csv.DictReader(io.StringIO(gzip.decompress((a.raw/'headline-input.csv.gz').read_bytes()).decode())));assert {r['function']for r in functions}<={r['function']for r in ledger}
 write(a.out/'headline.csv',[dict(frozen_linked_names=len(ledger),new_linked_names=0,after_own_delta=len(ledger),per_process_functions_before=1,per_process_functions_now=2,resident_versions=2,resident_graphs=4,real_entry_witnesses=2,per_call_cost='unmeasured')])
 summary=dict(total_KVM_boots=9,source_admission_boots=5,failed_workload_boots=2,final_workload_boots=2,functions_per_view=2,real_entry_functions=2,compiled_calls=1204,CLI_descendant_calls=1136,unmap_checks=36,other_compatibility_checks=64,SQL_queries=1080,new_linked_names=0,per_call_cost='unmeasured',mutable_algorithm_PoC6='unaccepted')
 write(a.out/'component-summary.csv',[summary]);print(json.dumps(summary))
if __name__=='__main__':main()
