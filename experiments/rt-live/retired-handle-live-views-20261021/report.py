#!/usr/bin/env python3
"""Closed producer handles cannot be revived by selecting a retained worker view."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('retired_handle_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('retired_handle_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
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
 comparisons=refusals=checks=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  positions=value(raw/(label+'-insertions.json.gz'));assert len(positions)==1;position=positions[0]
  retired=replies[position['retire_command']];assert retired['errno']==0 and retired['bindings']==[]and retired['history_depth']==0 and len(retired['retired'])==8
  for key,candidates in [('recent_command',{'__x64_sys_mmap':6,'__x64_sys_munmap':7}),('old_command',{'__x64_sys_mmap':0,'__x64_sys_munmap':1})]:
   index=position[key];state=replies[index];assert requests[index]['candidates']==candidates
   assert state['errno']==-125 and state['bindings']==[]and state['history_depth']==0 and state['recovery_pending']is False and state['selection_known']is True
   assert len(state['functions'])==2 and all(v['applied']is False and v['errno']==-22 and v['reason']=='invalid_resident_candidate'and v['stage']=='selection'for v in state['functions']);refusals+=1
  status=replies[position['status_command']];after=replies[position['after_command']]
  assert status['bindings']==after['bindings']==[]and status['history_depth']==after['history_depth']==0 and status['programs']==after['programs']
  programs=status['programs'];assert len(programs)==8 and all(v['resident']is False and v['lookup_errno']==0 for v in programs)
  assert {v['program_id']for v in programs}=={v['program_id']for v in retired['retired']}
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno']);job=replies[position['job_command']];assert job['pid']==application and job['running']is True and not job['errno']
  probe=replies[position['probe_command']];assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
  native=benefit.table(root,'native','recovery-probe.csv');assert len(native)==1 and list(native[0].values())==['6','0','8192','8192','12','22','33','44'];assert benefit.table(root,'compiled','retired-probe.csv')==native;checks+=12
  if label=='receipt-observed':assert not [v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(probe['pid'])and int(v['calls'])]
  offer=replies[position['after_command']+1];assert offer['op']=='offer_view'and offer['pid']==application and offer['acknowledged']is True and offer['offered_view']=={'history':0,'bindings':[]}
  join=replies[position['after_command']+2];assert join['op']=='join'and not join['errno']and join['pid']==application and join['children_drained']is True
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  add(kind='retired handle refusal',run=label,metric='closed_handles_remain_unusable',value=2,detail='recent and original resident indices both refuse after producer retirement; selection/history remain empty; separate probe executes native mapping calls with no compiled entries; application later executes retained views; final original program IDs disappear after drain and observer removal')
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==144 and refusals==6 and checks==36
 for metric,number in [('retired_handle_batch_refusals',refusals),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-retired-handle-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
