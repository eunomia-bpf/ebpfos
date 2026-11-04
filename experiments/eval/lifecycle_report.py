#!/usr/bin/env python3
"""Extract ordinary-cohort and persistent-address-space rollback experiments."""
import argparse,csv,gzip,json,re,statistics
from collections import defaultdict
from pathlib import Path
from budget_report import text,rows,write,median,percentile
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',required=True,type=Path);a=p.parse_args();raw=a.raw
 labels={r['function']:r for r in rows(raw/'cohort-labels.csv.gz')};complete=[];work=[];checks=[];requests=[];loads=[];gaps=[];state=[];entries={};bodies=defaultdict(set)
 counted=defaultdict(set);progress_rows=[]
 for command_path in sorted(raw.rglob('*-command.json.gz')):
  arm=command_path.name.removesuffix('-command.json.gz');root=command_path.parent/arm;group=str(command_path.parent.relative_to(raw));command=json.loads(text(command_path));summary=root/'summary.json.gz';rc_path=root/'controller.rc.gz';rc=int(text(rc_path))if rc_path.exists()else'';ram=int(command['argv'][command['argv'].index('-m')+1]);key=dict(group=group,arm=arm,guest_memory_mib=ram)
  serial=command_path.parent/(arm+'-serial.log.gz')
  if serial.exists():
   for sequence,match in enumerate(re.findall(r'EV_PROGRESS ([^\r\n]+)',text(serial))):
    memory=re.search(r' mem_available_kib=(\d+)$',match);progress_rows.append(dict(**key,sequence=sequence,stage=match[:memory.start()]if memory else match,mem_available_kib=memory[1]if memory else''))
  if not summary.exists():
   serial=command_path.parent/(arm+'-serial.log.gz');progress=re.findall(r'EV_PROGRESS ([^\r\n]+)',text(serial))if serial.exists()else[]
   complete.append(dict(**key,status='incomplete'if rc==''else'controller-failed',controller_rc=rc,bindings='',native='',errors='',entry_byte_checks=0,clock='',image_sha256=command['image_sha256'],last_progress=progress[-1]if progress else''));continue
  s=json.loads(text(summary));assert rc==0 and s['errors']==0,(root,s)
  for phase in ['before','after']:assert text(root/('clock-'+phase+'.gz')).strip()=='tsc'
  key['bindings']=s['functions'];byte_rows=rows(root/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in byte_rows)
  complete.append(dict(group=group,arm=arm,guest_memory_mib=ram,status='complete',controller_rc=rc,bindings=s['functions'],native=s['native'],errors=s['errors'],entry_byte_checks=len(byte_rows),clock='tsc',image_sha256=command['image_sha256'],last_progress=''))
  for r in rows(root/'checks.csv.gz'):
   assert r['passed']=='1',(root,r)
   if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
  checks.append(dict(**key,check='entry-byte-matches',result=len(byte_rows),expected=len(byte_rows),passed=1))
  if (root/'faulty-replacement.verifier.gz').exists():
   assert "invalid mem access 'scalar'"in text(root/'faulty-replacement.verifier.gz')
   checks.append(dict(**key,check='real-replacement-scalar-rejection',result=1,expected=1,passed=1))
  loads.extend(dict(**key,**r)for r in rows(root/'loads.csv.gz'));switch=rows(root/'switch.csv.gz');requests.extend(dict(**key,**r)for r in switch)
  windows=[(int(r['begin_ns']),int(r['end_ns']))for r in switch if r['step'].startswith('loaded-switch-')];values=defaultdict(list)
  for r in rows(root/'heartbeat.csv.gz'):
   end=int(r['actual_ns']);begin=end-int(r['gap_ns']);overlap=any(begin<hi and end>=lo for lo,hi in windows);values['overlaps-switch'if overlap else'outside-switch'].append(int(r['gap_ns']))
  for window,v in values.items():gaps.append(dict(**key,window=window,samples=len(v),median_ns=median(v),p99_ns=percentile(v,.99),maximum_ns=max(v)))
  for r in rows(root/'workloads.csv.gz'):
   assert r['rc']=='0';work.append(dict(**key,**r));bodies[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
  if (root/'lifecycle.csv.gz').exists():
   rs=rows(root/'lifecycle.csv.gz');assert [r['phase']for r in rs]==list(map(str,range(6)))
   assert all(r['data_ok']=='1'for r in rs)
   assert rs[-1]['remaining']=='0'and rs[-1]['current_limit']==rs[-1]['original_limit']
   assert rs[4]['probe_errno']=='0'
   state.extend(dict(**key,phase_name=['warm','pressure','after-code-action','source-repair','limit-restored','cleanup'][int(r['phase'])],**r)for r in rs)
  if group in ['coverage','coverage4g']:
   native=arm.startswith('native');counted[group].add('native'if native else'compiled')
   for r in rows(root/'count-attachments.csv.gz'):assert r['rc']=='0'
   for r in rows(root/'hits.csv.gz'):
    name=r['function'];label=labels[name];entry_key=group,name
    if entry_key not in entries:entries[entry_key]=dict(group=group,guest_memory_mib=ram,function=name,module=label['module'],newly_linked=label['newly_linked'],canonical_BusyBox_member=label['canonical_BusyBox_member'],native_fixed_calls=0,first_fixed_calls=0,second_fixed_calls=0,native_concurrent_calls=0,compiled_concurrent_calls=0)
    which='native'if native else'first'if r['version']=='1'else'second'
    if r['phase']=='2':entries[entry_key][which+'_fixed_calls']+=int(r['entries'])
    if r['phase']=='1':entries[entry_key]['native_concurrent_calls'if native else'compiled_concurrent_calls']+=int(r['entries'])
 for job,outputs in bodies.items():assert len(outputs)==1,(job,'fixed-work output differs')
 ratios=[]
 for group in sorted({r['group']for r in work}):
  for job in sorted({r['workload']for r in work if r['group']==group}):
   rs=[r for r in work if r['group']==group and r['workload']==job];baseline=[int(r['duration_ns'])for r in rs if r['version']=='0']
   if not baseline:continue
   for version in ['1','2']:
    values=[int(r['duration_ns'])for r in rs if r['version']==version]
    if values:ratios.append(dict(group=group,bindings=rs[0]['bindings'],workload=job,version=version,samples=len(values),native_samples=len(baseline),native_median_ns=median(baseline),compiled_median_ns=median(values),compiled_over_native=median(values)/median(baseline)))
 modules=[]
 for group,module in sorted({(r['group'],r['module'])for r in entries.values()}):
  counted_native='native'in counted[group];counted_compiled='compiled'in counted[group]
  rs=[r for r in entries.values()if r['module']==module and r['group']==group];modules.append(dict(group=group,guest_memory_mib=rs[0]['guest_memory_mib'],module=module,installed=len(rs),newly_linked=sum(r['newly_linked']=='True'for r in rs),canonical_members=sum(r['canonical_BusyBox_member']=='True'for r in rs),native_fixed_observed=sum(r['native_fixed_calls']>0 for r in rs)if counted_native else'',compiled_fixed_observed=sum(r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs)if counted_compiled else'',new_native_fixed_observed=sum(r['newly_linked']=='True'and r['native_fixed_calls']>0 for r in rs)if counted_native else''))
 for r in entries.values():
  counted_native='native'in counted[r['group']];counted_compiled='compiled'in counted[r['group']]
  if not counted_native:r['native_fixed_calls']=r['native_concurrent_calls']=''
  if not counted_compiled:r['first_fixed_calls']=r['second_fixed_calls']=r['compiled_concurrent_calls']=''
 for path,data in [('coverage/ready254-progress.csv',progress_rows),('coverage/ready254-entry-hits.csv',list(entries.values())),('coverage/ready254-modules.csv',modules),('overhead/ready254-workloads.csv',work),('overhead/ready254-ratios.csv',ratios),('switching/ready254-requests.csv',requests),('switching/ready254-loads.csv',loads),('switching/ready254-disruption.csv',gaps),('safety/lifecycle-checks.csv',checks),('safety/lifecycle-completions.csv',complete),('usefulness/lifecycle-states.csv',state)]:write(HERE/path,data)
 diagnostics=[]
 for log in sorted(raw.glob('*.log.gz')):
  try:header=json.loads(text(log).splitlines()[0])
  except(ValueError,IndexError):continue
  if 'rc'in header:diagnostics.append(dict(stage=log.name,host_rc=header['rc'],raw=str(log)))
 write(HERE/'usefulness/lifecycle-preparation.csv',diagnostics)
 print(json.dumps(dict(completed=sum(r['status']=='complete'for r in complete),incomplete=sum(r['status']!='complete'for r in complete),timings=len(work),entry_checks=sum(r['entry_byte_checks']for r in complete),modules=modules,lifecycle=state),indent=2))
if __name__=='__main__':main()
