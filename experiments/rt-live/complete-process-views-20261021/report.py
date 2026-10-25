#!/usr/bin/env python3
"""Keep a refused complete request out of both live process views."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('complete_process_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('complete_process_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
def packed(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination):
 benefit.report(raw,destination,observed='receipt-observed',units=(32,400))
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0])
 for row in rows:
  if row['metric']=='checked_queries':row['metric']='checked_page_reads'
  row['detail']=row['detail'].replace('whole SQLite pair','whole page-scan and sparse-read pair')
 def add(**values):rows.append({k:values.get(k,'')for k in columns})
 pinned.shared_buffers(raw,add);pinned.pinned_pages(raw,add)
 failed=0;observed=0;comparisons=0;probe_checks=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=packed(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare'])
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1]
  add(kind='executed kernel',run=label,metric='version',value=identities[0])
  receipt=packed(raw/(label+'-command.json.gz'));assert receipt['rc']==0
  commands=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno']);join=next(v for v in replies if v['op']=='join')
  assert join['pid']==application and join['children_drained']is True and not join['errno']
  native=benefit.table(root,'native','refusal-probe.csv');assert len(native)==1 and native[0]==dict(zip(['checks','errors','mapped_bytes','zero_bytes','first','second','third','last'],['6','0','8192','8192','12','22','33','44']))
  probe_checks+=6
  for insertion in packed(raw/(label+'-insertions.json.gz')):
   i=insertion['failed_command'];command=commands[i];before=replies[i-1];refused=replies[i];status=replies[insertion['status_command']];job=replies[insertion['job_command']];probe=replies[insertion['probe_command']]
   version=3 if insertion['phase']=='original'else 4
   assert command['require_all']is True and command['candidates']=={'__x64_sys_mmap':0,'__x64_sys_munmap':999}
   assert refused['errno']==-125 and refused['selection_known']is True and refused['recovery_pending']is False
   assert before['bindings']==refused['bindings']==status['bindings']and before['history_depth']==refused['history_depth']==status['history_depth']==version
   assert {v['version']for v in status['bindings']}=={version}
   outcomes={v['function']:v for v in refused['functions']};assert len(outcomes)==2 and all(v['applied']is False for v in outcomes.values())
   assert outcomes['__x64_sys_mmap']['candidate']==0 and outcomes['__x64_sys_mmap']['stage']=='resident'and outcomes['__x64_sys_mmap']['reason']=='component_incomplete'and outcomes['__x64_sys_mmap']['errno']==-125
   assert outcomes['__x64_sys_munmap']['reason']=='invalid_resident_candidate'and outcomes['__x64_sys_munmap']['errno']==-22
   assert job['pid']==application and job['running']is True and not job['errno']
   assert probe['errno']==0 and probe['children_drained']is True and probe['differential']['equal']is True
   assert len({probe['pid'],probe['supervisor_pid'],application})==3 and probe['retained_offer_leases']==probe['released_offer_leases']==0
   following=replies[insertion['probe_command']+1];assert following['op']=='offer_view'and following['pid']==application and following['acknowledged']is True
   assert following['offered_view']['bindings']==status['bindings']
   actual=benefit.table(root,'compiled','refusal-probe-'+insertion['phase']+'.csv');assert actual==native;probe_checks+=6
   if label=='receipt-observed':
    counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(probe['pid'])]
    assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',version,1),('__x64_sys_munmap',version,1)}
    assert all(v['tgid']==v['pid']for v in counts);observed+=2
   failed+=1
   add(kind='complete process request',run=label,cell=insertion['phase'],metric='refused_batch_preserves_view',value=1,detail=f'application_pid={application};probe_pid={probe["pid"]};supervisor_pid={probe["supervisor_pid"]};selected_version={version};history={status["history_depth"]};resident mmap candidate 0 refused with invalid munmap candidate 999; probe matches separate native Linux; next application view handoff acknowledged')
  # Every retained C protocol checks its own live state and emits an error count.
  protocols=checks=0
  for path in (root/'compiled').glob('*.csv.gz'):
   records=benefit.table(root,'compiled',path.name[:-3])
   if records and all('checks'in v and 'errors'in v for v in records):
    assert all(int(v['errors'])==0 and int(v['checks'])>0 for v in records);protocols+=1;checks+=sum(int(v['checks'])for v in records)
  add(kind='retained state checks',run=label,metric='compiled_protocol_tables',value=protocols)
  add(kind='retained state checks',run=label,metric='compiled_checks',value=checks)
 assert failed==6 and observed==4 and comparisons==147 and probe_checks==54
 initial_boots=0
 for name,command,diagnostic in [('initial-single-tree','initial-single-tree-command.json.gz','errno": -16'),('initial-receipt-checker','initial-receipt-checker-receipt-observed-command.json.gz','exec overlapped owned background process tree')]:
  if not(raw/command).exists():continue
  receipt=packed(raw/command);assert receipt['rc']==1 and diagnostic in receipt['stderr']
  for arm in ['native','compiled']:
   assert gzip.decompress((raw/name/arm/'launch.rc.gz').read_bytes()).strip()==b'0'
  initial_boots+=2
  add(kind='counterexample',metric=name,value=1,detail='both guest exports completed; original raw failure retained: '+diagnostic)
 test=packed(raw/'host-tests-command.json.gz');assert test['rc']==0 and 'Ran 64 tests'in test['stderr']and 'skipped=1'in test['stderr']
 add(kind='host diagnostic',metric='tests_run',value=64,detail='63 passed; 1 retained manager ELF test skipped because its regenerable input was retired; includes real descendant/channel/descriptor controls')
 helper=packed(raw/'pinned-helper-retained-command.json.gz');assert helper['rc']==0 and helper['equal']is True
 add(kind='host diagnostic',metric='retained_pinned_report_bytes_equal',value=1,detail='factoring protocol checks preserves the earlier CSV exactly')
 for metric,value in [('complete_batch_refusals',failed),('probe_observed_compiled_entries',observed),('probe_checks',probe_checks),('native_stdout_comparisons',comparisons),('all_recorded_kvm_boots',6+initial_boots),('new_linked_names',0)]:add(kind='summary',metric=metric,value=value)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-complete-process-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
