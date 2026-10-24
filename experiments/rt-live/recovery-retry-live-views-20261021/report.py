#!/usr/bin/env python3
"""Check repeated recovery failures without releasing application version leases."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('retry_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('retry_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination):
 benefit.report(raw,destination,observed='receipt-observed',units=(32,400))
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0])
 for row in rows:
  if row['metric']=='checked_queries':row['metric']='checked_page_reads'
  row['detail']=row['detail'].replace('whole SQLite pair','whole page-scan and sparse-read pair')
 def add(**values):rows.append({k:values.get(k,'')for k in columns})
 pinned.shared_buffers(raw,add);pinned.pinned_pages(raw,add)
 comparisons=recoveries=entries=checks=failed_retries=blocked_mutations=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno']);join=next(v for v in replies if v['op']=='join');assert join['pid']==application and not join['errno']and join['children_drained']is True
  native=benefit.table(root,'native','recovery-probe.csv');assert len(native)==1 and list(native[0].values())==['6','0','8192','8192','12','22','33','44'];checks+=6
  insertions=value(raw/(label+'-insertions.json.gz'));assert len(insertions)==2
  transports=sorted((root/'compiled/session-0').glob('*.transport.csv.gz'));assert len(transports)==6
  transport_rows=[list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))[0]for p in transports]
  assert sorted((v['mode'],v['map_flags'],v['prepare_errno'])for v in transport_rows)==[('frozen','0','0')]*3+[('write-only','16','0')]*3
  for position in insertions:
   phase=position['phase'];wanted=3 if phase=='frozen'else 4
   before=replies[position['failed_command']-1];failed=replies[position['failed_command']];status=replies[position['status_command']];blocked=replies[position['blocked_command']];retire=replies[position['retire_command']];job=replies[position['job_command']];recovered=replies[position['recover_command']];probe=replies[position['probe_command']]
   assert requests[position['failed_command']]['selection_transport']==phase
   assert failed['errno']==-1 and all(v['applied']is False and v['stage']=='publication'and v['errno']==-1 for v in failed['functions'])
   assert before['bindings']==failed['bindings']==status['bindings']==retire['bindings']==recovered['bindings']and all(v['history_depth']==wanted for v in [before,failed,status,retire,recovered])
   assert {v['version']for v in before['bindings']}=={wanted}
   for state in [failed,status,blocked,retire]:assert state['recovery_pending']is True and state['selection_known']is False
   programs=status['programs'];assert len(programs)==wanted*2 and all(v['resident']is True and not v['lookup_errno']for v in programs)
   for key in ['retry_same_command','retry_other_command','commit_command','link_blocked_command','unlink_blocked_command']:
    state=replies[position[key]];assert state['errno']==(-1 if key.startswith('retry_')else -130)
    assert state['recovery_pending']is True and state['selection_known']is False and state['recovered_pending']is False
    assert state['bindings']==before['bindings']and state['history_depth']==wanted and not any(v.get('applied')for v in state['functions'])
   repeated=replies[position['retry_status_command']];assert repeated['programs']==programs and repeated['bindings']==before['bindings']and repeated['history_depth']==wanted and repeated['recovery_pending']is True and repeated['selection_known']is False
   offered_blocked=replies[position['offer_command']];assert offered_blocked['errno']==-130 and not offered_blocked.get('delivered')and not offered_blocked.get('acknowledged')and 'pid'not in offered_blocked and 'offered_view'not in offered_blocked
   spawn=replies[position['spawn_command']];assert spawn['errno']==-130 and spawn['recovery_pending']is True and spawn['selection_known']is False and 'pid'not in spawn and 'supervisor_pid'not in spawn and 'inherited_views'not in spawn
   assert not(root/'compiled'/('recovery-probe-'+phase+'-spawn-blocked.csv.gz')).exists()
   failed_retries+=2;blocked_mutations+=3

   assert blocked['errno']==-130 and 'pid'not in blocked and 'supervisor_pid'not in blocked
   assert not(root/'compiled'/('recovery-probe-'+phase+'-blocked.csv.gz')).exists()
   assert retire['errno']==-130 and retire['retired']==[]and retire['detached_observers']==0
   assert job['pid']==application and job['running']is True and not job['errno']
   assert recovered['errno']==0 and recovered['recovered_pending']is True and recovered['recovery_pending']is False and recovered['selection_known']is True
   assert probe['errno']==0 and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
   assert benefit.table(root,'compiled','recovery-probe-'+phase+'-recovered.csv')==native;checks+=6
   offered=replies[position['probe_command']+1];assert offered['op']=='offer_view'and offered['pid']==application and offered['acknowledged']is True and offered['offered_view']['bindings']==before['bindings']
   if label=='receipt-observed':
    counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(probe['pid'])]
    assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',wanted,1),('__x64_sys_munmap',wanted,1)}and all(v['tgid']==v['pid']for v in counts);entries+=2
   recoveries+=1
   add(kind='publication recovery',run=label,cell=phase,metric='recovered_without_history_pop',value=1,detail=f'publication and both recovery retry modes fail with real map permissions; selection remains explicitly unknown; handoff/spawn/exec/commit/link/unlink/retire stay blocked without child, delivery or closed handle; healthy recovery restores view {wanted}, which executes and is acknowledged')
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==147 and recoveries==6 and entries==4 and checks==54
 assert failed_retries==12 and blocked_mutations==18
 for metric,number in [('publication_barrier_recoveries',recoveries),('observed_recovered_entries',entries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('failed_recovery_retries',failed_retries),('blocked_commit_link_unlink',blocked_mutations),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-recovery-retry-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
