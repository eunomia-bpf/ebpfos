#!/usr/bin/env python3
"""Extract a verified policy revision, its live refusal controls and resource costs."""
import argparse,json,re
from collections import defaultdict
from pathlib import Path
from budget_report import text,rows,write,median,percentile
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 complete=[];checks=[];admissions=[];work=[];memory=[];threads=[];resources=[];lifecycle=[];refusals=[];stats=[];hits=[];loads=[];switches=[];gaps=[];misses=[];outputs=defaultdict(set)
 for command_path in sorted(raw.rglob('*-command.json.gz')):
  arm=command_path.name.removesuffix('-command.json.gz');root=command_path.parent/arm;group=str(command_path.parent.relative_to(raw));key=dict(group=group,arm=arm)
  if not(root/'summary.json.gz').exists():complete.append(dict(**key,status='incomplete',controller_rc='',errors='',entry_checks=0));continue
  s=json.loads(text(root/'summary.json.gz'));rc=int(text(root/'controller.rc.gz'));ok=rc==0 and s['errors']==0
  bs=rows(root/'entry-bytes.csv.gz');complete.append(dict(**key,status='complete'if ok else'controller-failed',controller_rc=rc,errors=s['errors'],entry_checks=len(bs)))
  if ok:assert all(r['matched']=='1'for r in bs)
  assert [text(root/('clock-'+phase+'.gz')).strip()for phase in ['before','after']]==['tsc','tsc']
  for r in rows(root/'checks.csv.gz'):
   if ok:assert r['passed']=='1',(root,r)
   if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
  loads.extend(dict(**key,**r)for r in rows(root/'loads.csv.gz'))
  switch=rows(root/'switch.csv.gz');switches.extend(dict(**key,**r)for r in switch);windows=[(int(r['begin_ns']),int(r['end_ns']))for r in switch if r['step'].startswith('loaded-switch-')];intervals=defaultdict(list)
  for r in rows(root/'heartbeat.csv.gz'):
   end=int(r['actual_ns']);begin=end-int(r['gap_ns']);intervals['overlaps-switch'if any(begin<hi and end>=lo for lo,hi in windows)else'outside-switch'].append(int(r['gap_ns']))
  for window,values in intervals.items():gaps.append(dict(**key,window=window,samples=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
  if not ok:continue
  obs=rows(root/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(obs),recursion_misses=sum(int(r['recursion_misses'])for r in obs)))
  for r in rows(root/'workloads.csv.gz'):
   assert r['rc']=='0';work.append(dict(**key,**r));outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
   if r['workload']=='memory-mappings':
    values=rows(root/('extra-'+r['sequence']+'-memory.csv.gz'));assert len(values)==1 and values[0]['fork_cow_checks']=='1';memory.append(dict(**key,sequence=r['sequence'],version=r['version'],**values[0]))
   if r['workload']=='threaded-memory':
    for item in rows(root/('thread-'+r['sequence']+'-threads.csv.gz')):
     assert item['failed_workers']==item['remaining_vmas']=='0'and item['online_cpus']=='4';assert int(item['completed_pairs'])==int(item['threads'])*int(item['rounds_per_thread']);threads.append(dict(**key,sequence=r['sequence'],version=r['version'],**item))
   if r['workload']=='memory-resources':
    for item in rows(root/('resource-'+r['sequence']+'-resources.csv.gz')):
     assert item['remaining_vmas']=='0'and item['restored_map_limit']=='65530';resources.append(dict(**key,sequence=r['sequence'],version=r['version'],**item))
  if not s['native']:
   for version,label in [('1','first'),('2','second')]:
    stem='is_mergeable_anon_vma-'+label;export=next(r for r in rows(root/(stem+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(root/(stem+'.verifier.gz')));assert match
    admissions.append(dict(**key,version=version,root_jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
   assert "invalid mem access 'scalar'"in text(root/'faulty-replacement.verifier.gz')
  if(root/'live-refusal.csv.gz').exists():
   for item in rows(root/'live-refusal.csv.gz'):
    assert int(item['admission_rc'])<0 and item['entry_matched']=='1'and item['reported_state']==item['active_version']and item['before_work_rc']==item['after_work_rc']=='0';assert int(item['after_window_calls'])>0 and item['counter_rc']=='0'
    stem='live-faulty-'+item['active_version']+'-'+item['attempt'];assert "invalid mem access 'scalar'"in text(root/(stem+'.verifier.gz'));refusals.append(dict(**key,**item))
  if(root/'lifecycle.csv.gz').exists():lifecycle.extend(dict(**key,**r)for r in rows(root/'lifecycle.csv.gz'))
  if(root/'merge-stats.csv.gz').exists():
   rs=rows(root/'merge-stats.csv.gz')
   for version in ['0','1','2']:
    vs=[r for r in rs if r['version']==version];totals={field:sum(int(r[field])for r in vs)for field in vs[0]if field not in ['version','cpu']};stats.append(dict(**key,version=version,**totals))
  if(root/'hits.csv.gz').exists():
   rs=rows(root/'hits.csv.gz')
   for version,phase in sorted({(r['version'],r['phase'])for r in rs}):hits.append(dict(**key,version=version,phase=phase,calls=sum(int(r['entries'])for r in rs if r['version']==version and r['phase']==phase)))
 for job,bodies in outputs.items():assert len(bodies)==1,(job,'fixed output differs')
 benefit=[]
 for group in sorted({r['group']for r in memory}):
  rs=[r for r in memory if r['group']==group];v={version:[float(r['ns_per_pair'])for r in rs if r['version']==version]for version in ['0','1','2']}
  benefit.append(dict(group=group,native_samples=len(v['0']),first_samples=len(v['1']),second_samples=len(v['2']),native_ns_per_pair=median(v['0']),first_ns_per_pair=median(v['1']),second_ns_per_pair=median(v['2']),second_over_first=median(v['2'])/median(v['1'])if v['1']and v['2']else''))
 thread_summary=[]
 for group,count in sorted({(r['group'],int(r['threads']))for r in threads}):
  rs=[r for r in threads if r['group']==group and int(r['threads'])==count];item=dict(group=group,threads=count)
  for version,name in [('0','native'),('1','first'),('2','second')]:
   vs=[r for r in rs if r['version']==version];item[name+'_samples']=len(vs)
   for field in ['ns_per_pair','vmas_before','vmas_after','total_before','total_after']:item[name+'_'+field]=median([float(r[field])for r in vs])
  thread_summary.append(item)
 preparation=[]
 for stage in ['policy','storage','revision','emit']:
  body=text(raw/(stage+'.log.gz'));receipt=json.loads(body.splitlines()[0]);match=re.search(r'source_pointer_reads,(\d+)',body)
  preparation.append(dict(stage=stage,host_rc=receipt['rc'],source_pointer_reads=match[1]if match else''))
 for name,data in [('usefulness/single-user-preparation.csv',preparation),('usefulness/single-user-memory.csv',memory),('usefulness/single-user-benefit.csv',benefit),('usefulness/single-user-threads.csv',threads),('usefulness/single-user-thread-summary.csv',thread_summary),('usefulness/single-user-resources.csv',resources),('usefulness/single-user-lifecycle.csv',lifecycle),('usefulness/single-user-observer.csv',stats),('coverage/single-user-calls.csv',hits),('coverage/single-user-observer-misses.csv',misses),('overhead/single-user-workloads.csv',work),('safety/single-user-completions.csv',complete),('safety/single-user-checks.csv',checks),('safety/single-user-admissions.csv',admissions),('safety/single-user-refusals.csv',refusals),('switching/single-user-requests.csv',switches),('switching/single-user-loads.csv',loads),('switching/single-user-disruption.csv',gaps)]:write(HERE/name,data)
 print(json.dumps(dict(complete=complete,workloads=len(work),entry_checks=sum(r['entry_checks']for r in complete),benefit=benefit,thread_summary=thread_summary,observer=stats,resources=len(resources),lifecycle=lifecycle,refusals=len(refusals)),indent=2))
if __name__=='__main__':main()
