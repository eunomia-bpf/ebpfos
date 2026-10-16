#!/usr/bin/env python3
"""Report the matched 267-entry cohort, retained image mistakes and threaded policy work."""
import argparse,json,csv
from collections import defaultdict
from pathlib import Path
from budget_report import text,rows,write,median,percentile
HERE=Path(__file__).resolve().parent
PRIMARY={'coverage267','ordinary267-fixed/repeat-00','ordinary267-fixed/repeat-01','threads-bounded/repeat-00','threads-bounded/repeat-01'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 labels={r['function']:r for r in rows(raw/'cohort-labels.csv.gz')}
 prior={r['function']for r in csv.DictReader((HERE/'coverage/recovered-entries.csv').open())}
 outcomes=[];checks=[];work=[];loads=[];requests=[];gaps=[];misses=[];entries={};attachments=[];threaded=[];bytechecks=[]
 outputs=defaultdict(set)
 for command_path in sorted(raw.rglob('*-command.json.gz')):
  arm=command_path.name.removesuffix('-command.json.gz');root=command_path.parent/arm;group=str(command_path.parent.relative_to(raw));primary=group in PRIMARY
  command=json.loads(text(command_path));key=dict(group=group,arm=arm,primary=int(primary))
  rcfile=root/'controller.rc.gz';summary=root/'summary.json.gz'
  if not summary.exists():
   outcomes.append(dict(**key,status='incomplete',controller_rc=text(rcfile).strip()if rcfile.exists()else'',functions='',errors='',entry_checks=0,entry_matches=0,image_sha256=command['image_sha256']));continue
  s=json.loads(text(summary));rc=int(text(rcfile));ok=rc==0 and s['errors']==0;key['functions']=s['functions']
  bs=rows(root/'entry-bytes.csv.gz');outcomes.append(dict(**key,status='complete'if ok else'controller-failed',controller_rc=rc,errors=s['errors'],entry_checks=len(bs),entry_matches=sum(r['matched']=='1'for r in bs),image_sha256=command['image_sha256']))
  bytechecks.extend(dict(**key,**r)for r in bs)
  if primary and ok:assert all(r['matched']=='1'for r in bs)
  assert [text(root/('clock-'+phase+'.gz')).strip()for phase in ['before','after']]==['tsc','tsc']
  for r in rows(root/'checks.csv.gz'):
   if ok:assert r['passed']=='1',(root,r)
   if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
  loads.extend(dict(**key,**r)for r in rows(root/'loads.csv.gz'))
  switch=rows(root/'switch.csv.gz');requests.extend(dict(**key,**r)for r in switch)
  windows=[(int(r['begin_ns']),int(r['end_ns']))for r in switch if r['step'].startswith('loaded-switch-')];intervals=defaultdict(list)
  for r in rows(root/'heartbeat.csv.gz'):
   end=int(r['actual_ns']);begin=end-int(r['gap_ns']);intervals['overlaps-switch'if any(begin<hi and end>=lo for lo,hi in windows)else'outside-switch'].append(int(r['gap_ns']))
  for window,values in intervals.items():gaps.append(dict(**key,window=window,samples=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
  observer=rows(root/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(observer),recursion_misses=sum(int(r['recursion_misses'])for r in observer)))
  for r in rows(root/'workloads.csv.gz'):
   work.append(dict(**key,guest_complete=int(ok),**r))
   if not(primary and ok):continue
   assert r['rc']=='0';outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
   if r['workload']=='threaded-memory':
    rs=rows(root/('thread-'+r['sequence']+'-threads.csv.gz'));assert len(rs)==4
    for item in rs:
     assert item['failed_workers']=='0'and item['remaining_vmas']=='0'and int(item['completed_pairs'])==int(item['threads'])*int(item['rounds_per_thread'])and item['online_cpus']=='4'
     threaded.append(dict(**key,sequence=r['sequence'],version=r['version'],**item))
  attached=rows(root/'count-attachments.csv.gz');attachments.extend(dict(**key,**r)for r in attached)
  if group=='coverage267'and ok:
   assert len(attached)==s['functions']*(1 if s['native']else 2)and all(r['rc']=='0'for r in attached)
   for r in rows(root/'hits.csv.gz'):
    name=r['function'];label=labels[name]
    if name not in entries:entries[name]=dict(function=name,module=label['module'],new_since_ev254=int(name not in prior),canonical_BusyBox_member=label['canonical_BusyBox_member'],native_fixed_calls=0,first_fixed_calls=0,second_fixed_calls=0)
    which='native'if s['native']else'first'if r['version']=='1'else'second'
    if r['phase']=='2':entries[name][which+'_fixed_calls']+=int(r['entries'])
 for job,bodies in outputs.items():assert len(bodies)==1,(job,'fixed output differs')
 modules=[]
 for module in sorted({r['module']for r in entries.values()}):
  rs=[r for r in entries.values()if r['module']==module];modules.append(dict(module=module,installed=len(rs),new_since_ev254=sum(r['new_since_ev254']for r in rs),canonical_members=sum(r['canonical_BusyBox_member']=='True'for r in rs),native_observed=sum(r['native_fixed_calls']>0 for r in rs),compiled_observed=sum(r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs),new_compiled_observed=sum(r['new_since_ev254']and r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs)))
 ratios=[]
 for group in sorted({r['group']for r in work if r['primary']}):
  for job in sorted({r['workload']for r in work if r['group']==group}):
   rs=[r for r in work if r['group']==group and r['workload']==job and r['guest_complete']];v={version:[int(r['duration_ns'])for r in rs if r['version']==version]for version in ['0','1','2']}
   if not v['0']:continue
   for version in ['1','2']:
    if v[version]:ratios.append(dict(group=group,workload=job,version=version,native_samples=len(v['0']),compiled_samples=len(v[version]),native_median_ns=median(v['0']),compiled_median_ns=median(v[version]),compiled_over_native=median(v[version])/median(v['0'])))
 benefit=[]
 for group,threads in sorted({(r['group'],int(r['threads']))for r in threaded}):
  rs=[r for r in threaded if r['group']==group and int(r['threads'])==threads];v={version:[float(r['ns_per_pair'])for r in rs if r['version']==version]for version in ['0','1','2']}
  item=dict(group=group,threads=threads,native_samples=len(v['0']),old_samples=len(v['1']),new_samples=len(v['2']),native_ns_per_pair=median(v['0']),old_ns_per_pair=median(v['1']),new_ns_per_pair=median(v['2']),new_over_old=median(v['2'])/median(v['1'])if v['1']and v['2']else'')
  for version,name in [('0','native'),('1','old'),('2','new')]:
   for field in ['vmas_before','vmas_after','total_before','total_after']:item[name+'_'+field]=median([int(r[field])for r in rs if r['version']==version])
  benefit.append(item)
 for name,data in [('coverage/ready267-entries.csv',list(entries.values())),('coverage/ready267-modules.csv',modules),('coverage/ready267-attachments.csv',attachments),('coverage/ready267-observer-misses.csv',misses),('overhead/ready267-workloads.csv',work),('overhead/ready267-ratios.csv',ratios),('safety/ready267-completions.csv',outcomes),('safety/ready267-checks.csv',checks),('safety/ready267-entry-bytes.csv',bytechecks),('switching/ready267-requests.csv',requests),('switching/ready267-loads.csv',loads),('switching/ready267-disruption.csv',gaps),('usefulness/thread-samples.csv',threaded),('usefulness/thread-benefit.csv',benefit)]:write(HERE/name,data)
 print(json.dumps(dict(outcomes=outcomes,primary_workloads=sum(r['primary']and r['guest_complete']for r in work),primary_entry_matches=sum(r['entry_matches']for r in outcomes if r['primary']and r['status']=='complete'),modules=modules,benefit=benefit,ratios=ratios),indent=2))
if __name__=='__main__':main()
