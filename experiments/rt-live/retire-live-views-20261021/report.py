#!/usr/bin/env python3
"""A protected candidate cannot cause partial retirement of a free candidate."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('retire_live_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('retire_live_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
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
 comparisons=refusals=entries=checks=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno']);join=next(v for v in replies if v['op']=='join');assert join['pid']==application and not join['errno']and join['children_drained']is True
  native=benefit.table(root,'native','retirement-probe.csv');assert len(native)==1 and list(native[0].values())==['6','0','8192','8192','12','22','33','44'];checks+=6
  inserts=value(raw/(label+'-insertions.json.gz'));assert len(inserts)==1;position=inserts[0]
  before=replies[position['select_command']];failed=replies[position['failed_command']];status=replies[position['status_command']];job=replies[position['job_command']];again=replies[position['republish_command']]
  assert requests[position['failed_command']]['candidates']=={'__x64_sys_mmap':6,'__x64_sys_munmap':5}
  assert failed['errno']==-125 and failed['retired']==[]and failed['detached_observers']==0 and failed['selection_known']is True and failed['recovery_pending']is False
  assert before['bindings']==failed['bindings']==status['bindings']and before['history_depth']==failed['history_depth']==status['history_depth']==1
  assert {v['version']for v in status['bindings']}=={3}
  outcomes={v['function']:v for v in failed['functions']};assert set(outcomes)=={'__x64_sys_mmap','__x64_sys_munmap'}and all(v['applied']is False and v['stage']=='retirement'for v in outcomes.values())
  assert outcomes['__x64_sys_mmap']['reason']=='component_incomplete'and outcomes['__x64_sys_mmap']['errno']==-125
  assert outcomes['__x64_sys_munmap']['reason']=='candidate_in_use'and outcomes['__x64_sys_munmap']['errno']==-16
  programs=status['programs'];assert len(programs)==8 and {v['candidate']for v in programs}==set(range(8))and all(v['resident']is True and not v['lookup_errno']for v in programs)
  assert {v['function']:v['candidate']for v in again['bindings']}=={'__x64_sys_mmap':6,'__x64_sys_munmap':7}and again['history_depth']==2
  assert all(v['stage']=='resident'and v['applied']is True and not v['errno']for v in again['functions'])
  assert job['pid']==application and job['running']is True and not job['errno']
  for state,key,wanted in [('preserved','probe_command',3),('reused','reused_probe_command',4)]:
   probe=replies[position[key]];assert probe['errno']==0 and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
   assert benefit.table(root,'compiled','retirement-probe-'+state+'.csv')==native;checks+=6
   if label=='receipt-observed':
    counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(probe['pid'])]
    assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',wanted,1),('__x64_sys_munmap',wanted,1)}and all(v['tgid']==v['pid']for v in counts);entries+=2
  committed=replies[position['commit_command']];assert committed['history_depth']==0 and committed['bindings']==[]
  retired=replies[position['commit_command']+1];assert retired['op']=='retire'and not retired['errno']and len(retired['retired'])==8
  assert {v['program_id']for v in retired['retired']}=={v['program_id']for v in programs}
  offered=replies[position['commit_command']+2];assert offered['op']=='offer_view'and offered['pid']==application and offered['acknowledged']is True and offered['offered_view']['bindings']==[]
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  refusals+=1
  add(kind='retirement refusal',run=label,metric='free_candidate_preserved',value=1,detail='mmap candidate 6 is free; munmap candidate 5 is selected; complete request closes neither program nor observer; preserved view 3 executes, candidate 6 republishes in view 4 and executes; all eight producer handles then retire while application retains its independent views')
  add(kind='retirement readback',run=label,metric='original_program_ids_absent_after_application_drain',value=8)
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==147 and refusals==3 and entries==4 and checks==54
 for metric,number in [('atomic_retirement_refusals',refusals),('observed_preserved_and_reused_entries',entries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-retire-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
