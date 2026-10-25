#!/usr/bin/env python3
"""Read the shared memory-component workload and retain deeper source refusals."""
import argparse,csv,gzip,io,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/crash_analyze.py'),
  '--raw',str(a.raw),'--out',str(a.out),'--effect-trials','--inverse-failures','--memory-unmap'],check=True)
 source=[]
 for phase in ['source','source-current','locking-source','locking-eager']:
  compiled=read(a.raw/phase/'compiled.json.gz');verified={r['function']:r for r in read(a.raw/phase/'verified.json.gz')}
  prepared={r['function']:r for r in read(a.raw/phase/'prepared.json.gz')}
  for row in compiled:
   name=row['function'];v=verified[name].get('verdict',{});entry=prepared[name]
   reason=entry.get('reason','')
   if 'live allocation is not bound to kernel storage' in reason:reason='current_task: live allocation is not bound to kernel storage'
   if 'Unknown command line argument' in reason:reason="extractor does not support --direct-call-closure"
   source.append(dict(phase=phase,function=name,compiled=bool(row.get('ready')),stage=row.get('stage',''),
    verifier_attempted=bool(v.get('stock_verifier_attempted')),admitted=v.get('load_verification')=='admitted',
    entry_status=entry['status'],reason=reason,load_instructions=v.get('load_instructions',0)))
 write(a.out/'source-outcomes.csv',source)
 assert all(not r['compiled']for r in source if r['phase']=='source')
 for phase in ['source-current','locking-source']:
  helper=next(r for r in source if r['phase']==phase and r['function']=='__vm_munmap')
  assert not helper['compiled']and not helper['admitted']and helper['reason'].startswith('current_task:')
 assert sum(r['admitted']for r in source if r['phase']=='locking-source')==3
 assert sum(r['admitted']for r in source if r['phase']=='locking-eager')==1
 boots=[]
 for phase in ['source','source-current','locking-source','locking-eager']:
  serials=sorted((a.raw/phase/'verify/kvm').glob('*.serial.gz'))
  assert len(serials)==(0 if phase=='source'else 1)
  for path in serials:
   command=json.loads(gzip.decompress(path.read_bytes()).decode().splitlines()[0])
   assert '-enable-kvm'in command['argv']and command['rc']==0
   boots.append(dict(phase=phase,arm='source',image_sha256='',receipt=str(path.relative_to(a.raw))))
 for phase in ['failed-locking','missing-entry','final']:
  for arm in ['native','compiled']:
   path=a.raw/phase/(arm+'-command.json.gz');command=read(path);assert '-enable-kvm'in command['argv']
   boots.append(dict(phase=phase,arm=arm,image_sha256=command['image_sha256'],receipt=str(path.relative_to(a.raw))))
 assert len(boots)==9,len(boots)
 write(a.out/'boots.csv',boots)
 failed=a.raw/'failed-locking';launch=gzip.decompress((failed/'native/launch.rc.gz').read_bytes()).strip()
 serial=gzip.decompress((failed/'native-serial.log.gz').read_bytes())
 assert launch==b'4'and b'database is locked'in serial
 replies=[json.loads(line)for line in gzip.decompress((failed/'compiled/session-0/commands.jsonl.gz').read_bytes()).decode().splitlines()]
 execution=next(r for r in replies if r['op']=='exec');assert execution['wait_status']==1024 and execution['errno']!=0
 assert replies[-1]['active']==[]and replies[-1]['history_depth']==0
 write(a.out/'failed-locking.csv',[dict(arm='native',launch_rc=launch.decode(),workload_status=4,reason='FILE_LOCKING disabled; SQLite initial read locked'),dict(arm='compiled',launch_rc=0,workload_status=execution['wait_status'],reason='exec refused; producer restores native/history0')])
 replies=[json.loads(line)for line in gzip.decompress((a.raw/'missing-entry/compiled/session-0/commands.jsonl.gz').read_bytes()).decode().splitlines()]
 assert [r['errno']for r in replies]==[-125,-125,-22,-2,-2]
 refused=[]
 for command,reply in enumerate(replies[:2]):
  assert reply['active']==[]and reply['history_depth']==0
  by_name={r['function']:r for r in reply['functions']}
  assert by_name['vm_munmap']['reason']=='missing_native_entry'and by_name['vm_munmap']['stage']=='cold_link'
  assert by_name['vm_munmap']['errno']==-2
  for name in ['__x64_sys_mmap','__x64_sys_munmap']:assert by_name[name]['reason']=='component_incomplete'and not by_name[name]['applied']
  refused.extend(dict(command=command,**r)for r in reply['functions'])
 write(a.out/'missing-entry.csv',refused)
 write(a.out/'native-callers.csv',read(a.raw/'native-callers.json.gz'))
 before=gzip.decompress((a.raw/'native-base-config-before.gz').read_bytes()).decode().splitlines()
 after=gzip.decompress((a.raw/'native-base-config-final.gz').read_bytes()).decode().splitlines()
 removed=[r for r in before if r not in after];added=[r for r in after if r not in before]
 assert removed==['# CONFIG_FILE_LOCKING is not set']and added==['CONFIG_FILE_LOCKING=y'],(removed,added)
 write(a.out/'configuration.csv',[dict(removed=';'.join(removed),added=';'.join(added),live_layout_migration=False)])
 write(a.out/'identities.csv',read(a.raw/'final-identities.json.gz'))
 host=read(a.raw/'host-tests-final.json.gz');assert host['rc']==0
 tests=int(re.search(r'Ran (\d+) tests',host['stderr'])[1])
 legacy=read(a.raw/'legacy-readback.json.gz');previous=read(a.raw/'previous-component-readback.json.gz')
 assert legacy['byte_equal']and previous['equal']
 write(a.out/'host-controls.csv',[dict(check='final attribution/ownership suite',cases=tests,equal=True,new_KVM=0),dict(check='prior single-export inverse CSV readback',cases=legacy['core_CSVs'],equal=True,new_KVM=0),dict(check='prior two-export read-only CSV readback',cases=previous['CSVs'],equal=True,new_KVM=0)])
 baseline=read(a.raw/'headline-before.json.gz');ledger=list(csv.DictReader(io.StringIO(baseline['ledger'])))
 functions=rows(a.out/'live/functions.csv');names={r['function']for r in functions};known={r['function']for r in ledger}
 observed={r['function']for r in functions if int(r['execution_hits'])>0}
 assert names<=known and len(names)==2
 write(a.out/'headline.csv',[dict(baseline=baseline['commit'],frozen_union_names=len(known),union_after_own_delta=len(known),new_names=0,active_exports=2,observed_exports=len(observed),task_entry_refusals=1,covered_through_linked_callers=0,versions=2,per_call_cost='unmeasured',helper_body='current_task storage refused',full_PoCs_5_6='unaccepted')])
 summary=rows(a.out/'summary.csv')[0]
 assert summary['existing_entry_names']=='2'and summary['unmap_state_checks']=='60'
 assert summary['compiled_partial_inverse_refusals']==summary['compiled_retries']=='2'
 assert {r['function']for r in rows(a.out/'function-calls.csv')}==names
 write(a.out/'scope.csv',[dict(total_KVM_boots=len(boots),accepted_workload_boots=2,failed_prerequisite_boots=2,refused_component_boots=2,source_admission_boots=3,host_intake_failures=1,all_selected_exports_observed=observed==names,full_mutable_writer_replacement=False,new_timing_study=False)])
 print(json.dumps(dict(boots=len(boots),functions=2,new_names=0)))
if __name__=='__main__':main()
