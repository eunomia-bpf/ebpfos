#!/usr/bin/env python3
"""Read the public named-source intake and actual task-runtime receipts."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.named_cohort import rows,write
from runtime.process.task_cohort import collect

def obj(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);sources=[];selection=[];boots=[]
 for phase in ['before','after']:
  command=obj(a.raw/(phase+'-command.json.gz'))['argv'];assert '--functions-file'in command and '--native-build'in command and '--manifest'not in command
  assert obj(a.raw/(phase+'-result.json.gz'))['rc']==0
  summary=obj(a.raw/phase/'summary.json.gz');assert summary==dict(selected=5,compiled=0 if phase=='before'else 5,admitted=0 if phase=='before'else 4)
  for row in obj(a.raw/phase/'named-source-manifest.json.gz'):
   if phase=='before':assert row['source_error']=='no configured C source recipe'
   else:assert not row.get('source_error')and row['source_command'].endswith('.o.cmd')
   selection.append(dict(phase=phase,**row))
  for row in obj(a.raw/phase/'verified.json.gz'):
   verdict=row.get('verdict',{});sources.append(dict(phase=phase,function=row['function'],compiled=row['ready'],stage=row['stage'],admitted=bool(verdict.get('admitted')),stop=row.get('diagnostic')or verdict.get('load_verifier_message','')))
   if phase=='after'and row['function']=='__vm_munmap':assert verdict['load_verifier_message']=='R1 must be referenced or trusted'and 'untrusted_ptr_mm_struct'in verdict['verifier_log']
  for serial in (a.raw/phase).glob('**/kvm/*.serial.gz'):
   run=json.loads(gzip.decompress(serial.read_bytes()).splitlines()[0]);assert '-enable-kvm'in run['argv']and run['rc']==0
   boots.append(dict(phase=phase,arm='admission',serial=str(serial.relative_to(a.raw)),QEMU_rc=run['rc']))
 assert len(boots)==2
 _,metrics=collect(a.raw/'runtime',a.out/'live')
 commands=rows(a.out/'live/named-commands.csv');reply=[json.loads(row['reply'])for row in commands];assert len(reply)==15 and reply[2]['errno']==-125
 for key in ['active','bindings','history_depth','selection_known','recovery_pending']:assert reply[1][key]==reply[2][key]
 refused=reply[2]['functions'];assert len(refused)==5 and all(not r['applied']for r in refused)
 assert {r['function']:r['reason']for r in refused}=={'vm_munmap':'task_entry_unavailable','ksys_mmap_pgoff':'not_verified_current_image','__vm_munmap':'not_verified_current_image','__x64_sys_mmap':'component_incomplete','__x64_sys_munmap':'component_incomplete'}
 versions={str(v['version'])for i in [5,7]for v in reply[i]['offered_view']['bindings']};assert versions=={'4','5'}
 assert reply[9]['history_depth']==0 and len(reply[10]['retired'])==10 and reply[12]['children_drained']
 lifetimes=reply[-1]['programs'];assert len(lifetimes)==10 and all(not r['resident']and r['lookup_errno']==-2 for r in lifetimes)
 applications=[];checks=[];objects=[];pairs=[];offers=[]
 for arm in ['native','compiled']:
  run=obj(a.raw/'runtime'/(arm+'-command.json.gz'));assert '-enable-kvm'in run['argv'];boots.append(dict(phase='runtime',arm=arm,serial=arm+'-serial.log.gz',QEMU_rc=run.get('rc','')))
  identities=set()
  for group in range(2):
   data=table(a.raw/'runtime'/arm/f'applications-{group}.csv.gz');assert len(data)==5 and len({r['pid']for r in data})==1 and all(r['pid']==r['pgrp']and r['errors']=='0'and r['queries']==r['units']==('100'if group else'8')for r in data);applications.extend(dict(arm=arm,**r)for r in data)
   for category,count in [('checks',16),('unmap',9),('open',16)]:
    data=table(a.raw/'runtime'/arm/f'{category}-{group}.csv.gz');assert len(data)==count and all(r['errors']=='0'for r in data);checks.extend(dict(arm=arm,category=category,**r)for r in data)
   data=table(a.raw/'runtime'/arm/f'object-{group}.csv.gz');assert len(data)==1 and data[0]['access']=='0'and data[0]['bytes']=='67268608';identities.add((data[0]['device'],data[0]['inode']));objects.extend(dict(arm=arm,**r)for r in data)
   data=table(a.raw/'runtime'/arm/f'offers-{group}.csv.gz');assert len(data)==2 and all(r['errors']=='0'for r in data);offers.extend(dict(arm=arm,**r)for r in data)
  assert len(identities)==1
  data=table(a.raw/'runtime'/arm/'pairs.csv.gz');assert len(data)==5 and all(int(r['overlap_ns'])>0 and r['errors']=='0'for r in data);pairs.extend(dict(arm=arm,**r)for r in data)
 workers={r['pid']:r['group']for r in applications if r['arm']=='compiled'};parents={r['pid']:r['parent']for r in rows(a.out/'live/task-parents.csv')};calls=[]
 for row in rows(a.out/'live/task-counts.csv'):
  group=workers.get(parents.get(row['tgid'],''));calls.append(dict(group=group if group is not None else workers.get(row['tgid'],''),kind='CLI including loader'if group is not None else'worker/root diagnostics',**row))
 cli=[r for r in calls if r['kind'].startswith('CLI')];assert {(r['group'],r['version'],r['function'])for r in cli}=={(g,v,f)for g in ['0','1']for v in versions for f in ['__x64_sys_mmap','__x64_sys_munmap']}and all(int(r['calls'])>0 for r in cli)
 host=obj(a.raw/'host-controls.json.gz');assert host['rc']==0 and 'Ran 36 tests'in host['stderr']and '\nOK\n'in host['stderr'];assert 'FAILED (failures=2)'in gzip.decompress((a.raw/'before-host-controls.log.gz').read_bytes()).decode()
 for name,data in [('selection',selection),('sources',sources),('boots',boots),('upgrade-refusals',refused),('applications',applications),('checks',checks),('objects',objects),('offers',offers),('pairs',pairs),('entry-attribution',calls),('lifetimes',lifetimes),('native-archive-inputs',obj(a.raw/'native-archive-inputs.json.gz'))]:write(a.out/(name+'.csv'),data)
 summary=dict(requested_names=5,named_intake_before=0,named_intake_after=5,compiled_before=0,compiled_after=5,complete_admissions_after=4,existing_runtime_exports=2,new_linked_names=0,KVM_boots=len(boots),host_tests=36,baseline_host_failures=2,CLI_batches=len(applications),query_results=sum(int(r['queries'])for r in applications),compatibility_checks=64,unmap_checks=36,open_checks=64,overlapping_pairs=len(pairs),compiled_calls=metrics['positive_compiled_calls'],CLI_calls=sum(int(r['calls'])for r in cli),retired_candidate_IDs=10,per_call_cost='unmeasured',new_benefit_measurement=False,full_PoCs_5_6='unaccepted')
 write(a.out/'summary.csv',[summary]);assert all(q.stat().st_size<=1000000 for q in a.out.rglob('*.csv'));print(json.dumps(summary))
if __name__=='__main__':main()
