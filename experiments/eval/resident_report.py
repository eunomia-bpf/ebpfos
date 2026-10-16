#!/usr/bin/env python3
"""Report live refusal, recovered whole-cohort counting and its resource control."""
import argparse,csv,gzip,json,re
from collections import defaultdict
from pathlib import Path
from budget_report import text,rows,write,median,percentile
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',required=True,type=Path);a=p.parse_args();raw=a.raw
 labels={r['function']:r for r in rows(raw/'cohort-labels.csv.gz')};complete=[];work=[];checks=[];requests=[];loads=[];gaps=[];entries={};attachments=[];refusals=[];memory=[];fixed=[];limits=[];misses=[];outputs=defaultdict(set)
 for command_path in sorted(raw.rglob('*-command.json.gz')):
  arm=command_path.name.removesuffix('-command.json.gz');root=command_path.parent/arm;group=str(command_path.parent.relative_to(raw));command=json.loads(text(command_path));summary=root/'summary.json.gz';rcfile=root/'controller.rc.gz';rc=int(text(rcfile))if rcfile.exists()else'';ram=int(command['argv'][command['argv'].index('-m')+1]);key=dict(group=group,arm=arm,guest_memory_mib=ram)
  if not summary.exists():
   complete.append(dict(**key,status='incomplete',controller_rc=rc,bindings='',native='',errors='',entry_checks=0,clock='',image_sha256=command['image_sha256']));continue
  s=json.loads(text(summary));ok=rc==0 and s['errors']==0;key['bindings']=s['functions'];status='complete'if ok else'controller-failed'
  clocks=[text(root/('clock-'+phase+'.gz')).strip()for phase in ['before','after']];assert clocks==['tsc','tsc']
  byte_rows=rows(root/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in byte_rows)
  complete.append(dict(group=group,arm=arm,guest_memory_mib=ram,status=status,controller_rc=rc,bindings=s['functions'],native=s['native'],errors=s['errors'],entry_checks=len(byte_rows),clock='tsc',image_sha256=command['image_sha256']))
  for r in rows(root/'checks.csv.gz'):
   if ok:assert r['passed']=='1',(root,r)
   if not r['check'].startswith('read-native'):checks.append(dict(**key,guest_status=status,**r))
  checks.append(dict(**key,guest_status=status,check='entry-byte-matches',result=len(byte_rows),expected=len(byte_rows),passed=1))
  for r in rows(root/'count-attachments.csv.gz'):attachments.append(dict(**key,guest_status=status,**r))
  observer=rows(root/'observer-misses.csv.gz');misses.append(dict(**key,guest_status=status,observer_programs=len(observer),recursion_misses=sum(int(r['recursion_misses'])for r in observer)))
  fd=root/'fd-limits.csv.gz'
  if fd.exists():limits.extend(dict(**key,source='controller setrlimit',**r)for r in rows(fd))
  elif (root/'launcher-limits-after.gz').exists():
   values=[]
   for phase in ['before','after']:
    match=re.search(r'^Max open files\s+(\d+)\s+(\d+)',text(root/('launcher-limits-'+phase+'.gz')),re.M);assert match;values.extend(map(int,match.groups()))
   limits.append(dict(**key,source='launcher proc limits',soft_before=values[0],hard_before=values[1],soft_after=values[2],hard_after=values[3],setrlimit_rc=text(root/'raise-limit.rc.gz').strip()))
  loads.extend(dict(**key,guest_status=status,**r)for r in rows(root/'loads.csv.gz'))
  switch=rows(root/'switch.csv.gz');requests.extend(dict(**key,guest_status=status,**r)for r in switch);windows=[(int(r['begin_ns']),int(r['end_ns']))for r in switch if r['step'].startswith('loaded-switch-')];intervals=defaultdict(list)
  for r in rows(root/'heartbeat.csv.gz'):
   end=int(r['actual_ns']);begin=end-int(r['gap_ns']);intervals['overlaps-switch'if any(begin<hi and end>=lo for lo,hi in windows)else'outside-switch'].append(int(r['gap_ns']))
  for window,values in intervals.items():gaps.append(dict(**key,guest_status=status,window=window,samples=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
  for r in rows(root/'workloads.csv.gz'):
   work.append(dict(**key,guest_status=status,**r))
   if ok:
    assert r['rc']=='0';outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
    if r['workload']=='memory-mappings':fixed.extend(dict(**key,sequence=r['sequence'],version=r['version'],**v)for v in rows(root/('extra-'+r['sequence']+'-memory.csv.gz')))
  if not ok:continue
  live=root/'live-refusal.csv.gz'
  if live.exists():
   for r in rows(live):
    assert int(r['admission_rc'])<0 and r['entry_matched']=='1'and r['reported_state']==r['active_version']and r['before_work_rc']==r['after_work_rc']=='0'
    stem='live-faulty-'+r['active_version']+'-'+r['attempt'];assert "invalid mem access 'scalar'"in text(root/(stem+'.verifier.gz'))
    if arm.endswith('counted'):assert r['counter_rc']=='0'and int(r['after_window_calls'])>0
    refusals.append(dict(**key,**r))
   for path in sorted(root.glob('live-*-memory.csv.gz')):
    match=re.fullmatch(r'live-(before|after)-(\d)(?:-(\d))?-memory.csv.gz',path.name);assert match
    values=rows(path);assert len(values)==1 and values[0]['fork_cow_checks']=='1'
    log=path.name.removesuffix('-memory.csv.gz')+'.log.gz';outputs['live-memory'].add(text(root/log))
    memory.append(dict(**key,phase=match[1],version=match[2],attempt=match[3]if match[3]else'',**values[0]))
  if group in ['coverage-fixed','legacy-limit']:
   for r in rows(root/'count-attachments.csv.gz'):assert r['rc']=='0'
   for r in rows(root/'hits.csv.gz'):
    name=r['function'];label=labels[name];identity=group,name
    if identity not in entries:entries[identity]=dict(group=group,function=name,module=label['module'],newly_linked=label['newly_linked'],canonical_BusyBox_member=label['canonical_BusyBox_member'],native_fixed_calls=0 if group=='coverage-fixed'else'',first_fixed_calls=0,second_fixed_calls=0)
    which='native'if s['native']else'first'if r['version']=='1'else'second'
    if r['phase']=='2':entries[identity][which+'_fixed_calls']+=int(r['entries'])
 for job,bodies in outputs.items():assert len(bodies)==1,(job,'workload outputs differ')
 modules=[]
 for group,module in sorted({(r['group'],r['module'])for r in entries.values()}):
  rs=[r for r in entries.values()if r['group']==group and r['module']==module];modules.append(dict(group=group,module=module,installed=len(rs),newly_linked=sum(r['newly_linked']=='True'for r in rs),canonical_members=sum(r['canonical_BusyBox_member']=='True'for r in rs),native_fixed_observed=sum(int(r['native_fixed_calls'])>0 for r in rs)if group=='coverage-fixed'else'',compiled_fixed_observed=sum(r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs),new_compiled_observed=sum(r['newly_linked']=='True'and r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs)))
 benefit=[]
 for group in sorted({r['group']for r in fixed}):
  rs=[r for r in fixed if r['group']==group];v={version:[float(r['ns_per_pair'])for r in rs if r['version']==version]for version in ['0','1','2']};benefit.append(dict(group=group,native_samples=len(v['0']),old_samples=len(v['1']),new_samples=len(v['2']),native_ns_per_pair=median(v['0']),old_ns_per_pair=median(v['1']),new_ns_per_pair=median(v['2']),new_over_old=median(v['2'])/median(v['1'])if v['1']and v['2']else''))
 for name,data in [('coverage/recovered-entries.csv',list(entries.values())),('coverage/recovered-modules.csv',modules),('coverage/recovered-attachments.csv',attachments),('coverage/recovered-file-limits.csv',limits),('coverage/recovered-observer-misses.csv',misses),('overhead/resident-workloads.csv',work),('switching/resident-requests.csv',requests),('switching/resident-loads.csv',loads),('switching/resident-disruption.csv',gaps),('safety/resident-checks.csv',checks),('safety/resident-completions.csv',complete),('safety/resident-refusals.csv',refusals),('usefulness/resident-memory.csv',memory),('usefulness/resident-fixed.csv',fixed),('usefulness/resident-benefit.csv',benefit)]:write(HERE/name,data)
 print(json.dumps(dict(completed=sum(r['status']=='complete'for r in complete),failed=sum(r['status']!='complete'for r in complete),successful_entry_checks=sum(r['entry_checks']for r in complete if r['status']=='complete'),failed_entry_checks=sum(r['entry_checks']for r in complete if r['status']!='complete'),successful_workloads=sum(r['guest_status']=='complete'for r in work),refusals=len(refusals),modules=modules,benefit=benefit),indent=2))
if __name__=='__main__':main()
