#!/usr/bin/env python3
"""Read restored-build source rebasing and the scoped writer/runtime frontier."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write
from runtime.process.task_cohort import collect

def read(p):return gzip.decompress(p.read_bytes())
def obj(p):return json.loads(read(p))
def table(p):return list(csv.DictReader(read(p).decode().splitlines()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 sources=[];boots=[];layouts=[];preparations=[]
 for phase in ['setup-attempt','before','after','before-checked','after-checked']:
  rs=obj(a.raw/phase/'verified.json.gz');summary=obj(a.raw/phase/'summary.json.gz');assert summary['selected']==5
  for r in rs:
   v=r.get('verdict',{});sources.append(dict(phase=phase,function=r['function'],compiled=r['ready'],compiler_stage=r['stage'],admitted=bool(v.get('admitted')),load_rc=v.get('rc',''),stop=v.get('load_verifier_message')or v.get('verifier_message')or(str(r.get('diagnostic','')).splitlines()or[''])[0],compiled_providers=';'.join(r.get('source_component_imports',[])),object_sha256=r.get('elf_sha256','')))
  if phase in ['setup-attempt','before','after']:
   assert summary['admitted']==0
   for r in rs:
    if r['ready']and phase!='setup-attempt':assert r['verdict']['rc']==-95 and 'failed to prepare load attributes'in r['verdict']['libbpf_log']
  else:
   assert summary['admitted']==4 and summary['compiled']==(4 if phase=='before-checked'else 5)
   helper=next(r for r in rs if r['function']=='__vm_munmap')
   if phase=='before-checked':assert not helper['ready']and helper['stage']=='kernel-globals'and 'current_task'in helper['diagnostic']
   else:
    assert helper['ready']and helper['verdict']['rc']==-22 and helper['verdict']['load_verifier_message']=='R1 must be referenced or trusted'
    log=helper['verdict']['verifier_log'];assert 'untrusted_ptr_mm_struct'in log and 'call __mmap_lock_do_trace_start_locking#'in log
   assert next(r for r in rs if r['function']=='__x64_sys_mmap')['source_component_imports']==['ksys_mmap_pgoff']
   for r in obj(a.raw/phase/'prepared.json.gz'):preparations.append(dict(phase=phase,function=r['function'],status=r['status'],stage=r.get('stage','prepared'),reason=r.get('reason',''),component_functions=';'.join(r.get('component_imports',[]))))
  for serial in sorted((a.raw/phase).glob('**/kvm/*.serial.gz')):
   cmd=json.loads(read(serial).splitlines()[0]);assert '-enable-kvm'in cmd['argv']and cmd['rc']==0
   boots.append(dict(phase=phase,arm='source-load',scope='diagnostic:initial source/image setup'if phase=='setup-attempt'else'diagnostic:old libbpf load options'if phase in ['before','after']else'complete-load admission',serial=str(serial.relative_to(a.raw)),QEMU_rc=cmd['rc']))
 for phase,source_members,producer in [('before',176,0),('after',178,1)]:
  text=read(a.raw/(phase+'-source-layout.log.gz')).decode();assert f'members={source_members}/178'in text and f'ebpfos.percpu.pointer-producer={producer}'in text
  assert 'source-task-bytes=2368 native-task-bytes=2368'in text and 'ebpfos.percpu.symbol=0'in text and 'ebpfos.percpu.area=0'in text
  layouts.append(dict(phase=phase,source_members=source_members,image_members=178,source_bytes=2368,image_bytes=2368,checked_read_producer=producer,storage_rights=0))
 for phase in ['before','after']:
  # Reverification consumes identical initial objects; no compiler rule changes
  # explain the recovery from the short libbpf load-options object.
  assert read(a.raw/phase/'compiled.json.gz')==read(a.raw/(phase+'-checked')/'compiled.json.gz')
 _,metrics=collect(a.raw/'runtime',a.out/'live')
 records=rows(a.out/'live/named-commands.csv');reply=[json.loads(r['reply'])for r in records];request=[json.loads(r['request'])for r in records]
 assert len(reply)==15 and reply[2]['errno']==-125 and request[2]['require_all']
 for key in ['active','bindings','history_depth','selection_known','recovery_pending']:assert reply[1][key]==reply[2][key]
 assert all(not r['applied']for r in reply[2]['functions'])and len(reply[2]['functions'])==5
 refusals=[dict(**r)for r in reply[2]['functions']]
 assert {r['function']:r['reason']for r in refusals}=={'vm_munmap':'task_entry_unavailable','ksys_mmap_pgoff':'not_verified_current_image','__vm_munmap':'not_verified_current_image','__x64_sys_mmap':'component_incomplete','__x64_sys_munmap':'component_incomplete'}
 assert reply[2]['history_depth']==2 and reply[3]['ready']and reply[3]['view_channel']
 actual_versions={str(v['version'])for i in [5,7]for v in reply[i]['offered_view']['bindings']};assert actual_versions=={'4','5'}
 assert reply[9]['history_depth']==0 and len(reply[10]['retired'])==10 and reply[12]['children_drained']
 final=reply[-1];assert len(final['programs'])==10 and all(not r['resident']and r['lookup_errno']==-2 for r in final['programs'])
 apps=[];checks=[];pairs=[];worker_trials=[]
 for arm in ['native','compiled']:
  cmd=obj(a.raw/'runtime'/(arm+'-command.json.gz'));assert '-enable-kvm'in cmd['argv'];boots.append(dict(phase='runtime',arm=arm,scope='separate native differential and live component',serial=arm+'-serial.log.gz',QEMU_rc=cmd.get('rc',''),launch_rc=int(read(a.raw/'runtime'/arm/'launch.rc.gz'))))
  ids=set()
  for group in range(2):
   records=table(a.raw/'runtime'/arm/f'applications-{group}.csv.gz');assert len(records)==5 and len({r['pid']for r in records})==1
   assert all(r['pid']==r['pgrp']and r['errors']=='0'and r['units']==r['queries']==('100'if group else'8')for r in records)
   apps.extend(dict(arm=arm,**r)for r in records)
   for category in ['checks','unmap','open']:
    rs=table(a.raw/'runtime'/arm/f'{category}-{group}.csv.gz');assert all(r['errors']=='0'for r in rs);checks.extend(dict(arm=arm,category=category,**r)for r in rs)
   trials=table(a.raw/'runtime'/arm/f'offers-{group}.csv.gz');assert len(trials)==2 and all(r['errors']=='0'for r in trials)
   worker_trials.extend(dict(arm=arm,exercised=arm=='compiled',**r)for r in trials)
   inode=table(a.raw/'runtime'/arm/f'object-{group}.csv.gz');assert len(inode)==1 and inode[0]['bytes']=='67268608'and inode[0]['access']=='0';ids.add((inode[0]['device'],inode[0]['inode']))
  assert len(ids)==1
  rs=table(a.raw/'runtime'/arm/'pairs.csv.gz');assert len(rs)==5 and all(r['errors']=='0'and int(r['overlap_ns'])>0 for r in rs);pairs.extend(dict(arm=arm,**r)for r in rs)
 workers={r['pid']:r['group']for r in apps if r['arm']=='compiled'};parents={r['pid']:r['parent']for r in rows(a.out/'live/task-parents.csv')};calls=[]
 for r in rows(a.out/'live/task-counts.csv'):
  group=workers.get(parents.get(r['tgid'],''));calls.append(dict(kind='CLI including loader'if group is not None else'worker/root diagnostics',group=group if group is not None else workers.get(r['tgid'],''),**r))
 cli=[r for r in calls if r['kind'].startswith('CLI')];assert {(r['group'],r['version'],r['function'])for r in cli}=={(g,v,f)for g in ['0','1']for v in actual_versions for f in ['__x64_sys_mmap','__x64_sys_munmap']}
 assert all(int(r['calls'])>0 for r in cli)
 tests=read(a.raw/'host-controls.log.gz').decode();assert 'Ran 57 tests'in tests and '\nOK\n'in tests
 old=read(a.raw/'before-host-controls.log.gz').decode();assert 'FAILED (failures=2)'in old
 assert len(boots)==12
 comparisons=obj(a.raw/'source-comparison.json.gz')
 for name in ['mm/mmap.c','mm/vma.c','arch/x86/kernel/sys_x86_64.c']:assert len({r['sha256']for r in comparisons if r['path']==name})==1
 assert len({r['sha256']for r in comparisons if r['path']=='include/linux/sched.h'})==2
 for name,data in [('sources',sources),('preparation',preparations),('source-layout',layouts),('boots',boots),('upgrade-refusals',refusals),('applications',apps),('checks',checks),('worker-trials',worker_trials),('pairs',pairs),('entry-attribution',calls),('lifetimes',final['programs']),('identities',obj(a.raw/'identities.json.gz')),('source-comparison',comparisons),('runtime-inputs',obj(a.raw/'runtime-inputs.json.gz'))]:write(a.out/(name+'.csv'),data)
 write(a.out/'summary.csv',[dict(selected_roots=5,compiled_before=4,compiled_after=5,admitted_before=4,admitted_after=4,task_exports_running=2,new_names=0,KVM_boots=12,input_diagnostic_boots=2,load_options_diagnostic_boots=4,admission_boots=4,workload_boots=2,CLI_batches=len(apps),checked_query_results=sum(int(r['queries'])for r in apps),compatibility_checks=sum(r['category']=='checks'for r in checks),unmap_checks=sum(r['category']=='unmap'for r in checks),open_checks=sum(r['category']=='open'for r in checks),compiled_calls=metrics['positive_compiled_calls'],CLI_calls=sum(int(r['calls'])for r in cli),retired_candidate_IDs=10,per_call_cost='unmeasured',new_application_price=False,host_tests_passed=57,baseline_host_regressions=2,full_PoCs_5_6='unaccepted',next_barrier='current->mm reference/trust at native trace call')])
 for q in a.out.rglob('*.csv'):assert q.stat().st_size<=1000000
 print(json.dumps(rows(a.out/'summary.csv')[0]))
if __name__=='__main__':main()
