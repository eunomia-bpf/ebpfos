#!/usr/bin/env python3
"""Extract focused live memory-policy measurements and current entry counts."""
import argparse,csv,gzip,json,math,re,statistics
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent

def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(text(p).splitlines()))
def write(path,data):
 if not data:return
 with path.open('w',newline='')as f:
  writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)
 assert path.stat().st_size<=1000000,path

def median(values):return statistics.median(values)if values else''
def percentile(values,fraction):return sorted(values)[max(0,math.ceil(len(values)*fraction)-1)]if values else''
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--raw',type=Path,required=True);a=parser.parse_args();raw=a.raw
 work=[];memory=[];resources=[];complete=[];checks=[];requests=[];loads=[];gaps=[];stats=[];spans=[];outputs=defaultdict(set);entries={}
 labels={r['function']:r for r in rows(raw/'descriptor-labels.csv.gz')}
 admissions=[]
 for armroot in sorted(raw.rglob('controller.rc.gz')):
  root=armroot.parent;arm=root.name;group=str(root.parent.relative_to(raw));rc=int(text(armroot));summary=root/'summary.json.gz'
  if not summary.exists():
   complete.append(dict(group=group,arm=arm,controller_rc=rc,bindings='',native='',errors='',entry_byte_checks=0,clock='',image_sha256=''));assert rc!=0
   loads.extend(dict(group=group,arm=arm,bindings=1,**r)for r in rows(root/'loads.csv.gz'));continue
  s=json.loads(text(summary));assert rc==0 and s['errors']==0,(root,s)
  clocks=[text(root/('clock-'+phase+'.gz')).strip()for phase in ['before','after']];assert clocks==['tsc','tsc']
  byte_rows=rows(root/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in byte_rows)
  key=dict(group=group,arm=arm,bindings=s['functions']);command=json.loads(text(root.parent/(arm+'-command.json.gz')))
  complete.append(dict(group=group,arm=arm,controller_rc=rc,bindings=s['functions'],native=s['native'],errors=s['errors'],entry_byte_checks=len(byte_rows),clock='tsc',image_sha256=command['image_sha256']))
  for r in rows(root/'checks.csv.gz'):
   assert r['passed']=='1',(root,r)
   if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
  checks.append(dict(**key,check='entry-byte-matches',result=len(byte_rows),expected=len(byte_rows),passed='1'))
  fault=root/'faulty-replacement.verifier.gz'
  if fault.exists():
   assert "invalid mem access 'scalar'"in text(fault)
   checks.append(dict(**key,check='real-replacement-scalar-rejection',result=1,expected=1,passed='1'))
  loads.extend(dict(**key,**r)for r in rows(root/'loads.csv.gz'))
  switch=rows(root/'switch.csv.gz');requests.extend(dict(**key,**r)for r in switch)
  windows=[(int(r['begin_ns']),int(r['end_ns']))for r in switch if r['step'].startswith('loaded-switch-')];windows_gaps=defaultdict(list)
  for r in rows(root/'heartbeat.csv.gz'):
   end=int(r['actual_ns']);begin=end-int(r['gap_ns']);overlap=any(begin<hi and end>=lo for lo,hi in windows);windows_gaps['overlaps-switch'if overlap else'outside-switch'].append(int(r['gap_ns']))
  for window,values in windows_gaps.items():gaps.append(dict(**key,window=window,samples=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
  for r in rows(root/'workloads.csv.gz'):
   assert r['rc']=='0';work.append(dict(**key,**r));outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
   if r['workload']=='memory-mappings':
    data=rows(root/('extra-'+r['sequence']+'-memory.csv.gz'));assert len(data)==1 and data[0]['fork_cow_checks']=='1';memory.append(dict(**key,sequence=r['sequence'],version=r['version'],**data[0]))
   if r['workload']=='memory-resources':
    for resource in rows(root/('resource-'+r['sequence']+'-resources.csv.gz')):
     assert resource['remaining_vmas']=='0' and resource['restored_map_limit']=='65530';resources.append(dict(**key,sequence=r['sequence'],version=r['version'],**resource))
  if s['functions']==1 and not s['native']:
   for version,label in [('1','first'),('2','second')]:
    name='is_mergeable_anon_vma-'+label
    export=next(r for r in rows(root/(name+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma')
    match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(root/(name+'.verifier.gz')))
    assert match
    admissions.append(dict(**key,version=version,root_btf_id=export['btf_id'],root_jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
  if (root/'merge-stats.csv.gz').exists():
   for version in ['0','1','2']:
    rs=[r for r in rows(root/'merge-stats.csv.gz')if r['version']==version];totals={k:sum(int(r[k])for r in rs)for k in rs[0]if k not in ['version','cpu']};assert totals['read_failed']==0;stats.append(dict(**key,version=version,**totals))
  values=defaultdict(list);counters=defaultdict(lambda:defaultdict(int))
  for r in rows(root/'spans.csv.gz'):
   pair=r['function'],r['version']
   if r['ns']:values[pair].append(int(r['ns']))
   if r['sample']in ['0','']:
    for field in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']:counters[pair][field]+=int(r[field])
  for (name,version),v in values.items():spans.append(dict(**key,function=name,version=version,**counters[name,version],samples=len(v),median_ns=median(v),p99_ns=percentile(v,.99),maximum_ns=max(v)))
  if group=='coverage':
   native=arm.startswith('native')
   for r in rows(root/'count-attachments.csv.gz'):assert r['rc']=='0'
   for r in rows(root/'hits.csv.gz'):
    name=r['function'];label=labels[name]
    if name not in entries:entries[name]=dict(function=name,module=label['module'],newly_linked=label['newly_linked'],canonical_BusyBox_member=label['canonical_BusyBox_member'],native_fixed_calls=0,first_fixed_calls=0,second_fixed_calls=0,native_concurrent_calls=0,compiled_concurrent_calls=0)
    which='native'if native else'first'if r['version']=='1'else'second'
    if r['phase']=='2':entries[name][which+'_fixed_calls']+=int(r['entries'])
    if r['phase']=='1':entries[name]['native_concurrent_calls'if native else'compiled_concurrent_calls']+=int(r['entries'])
 for job,bodies in outputs.items():assert len(bodies)==1,(job,'fixed outputs differ')
 benefit=[]
 for group in sorted({r['group']for r in memory}):
  rs=[r for r in memory if r['group']==group];base=[float(r['ns_per_pair'])for r in rs if r['version']=='0'];old=[float(r['ns_per_pair'])for r in rs if r['version']=='1'];new=[float(r['ns_per_pair'])for r in rs if r['version']=='2'];whole={v:median([int(r['duration_ns'])for r in work if r['group']==group and r['workload']=='memory-mappings'and r['version']==v])for v in ['0','1','2']}
  benefit.append(dict(group=group,native_samples=len(base),old_samples=len(old),new_samples=len(new),native_ns_per_pair=median(base),old_ns_per_pair=median(old),new_ns_per_pair=median(new),new_over_old=median(new)/median(old)if old and new else'',native_command_ns=whole['0'],old_command_ns=whole['1'],new_command_ns=whole['2']))
 ratios=[]
 for group in sorted({r['group']for r in work}):
  for job in sorted({r['workload']for r in work if r['group']==group}):
   rs=[r for r in work if r['group']==group and r['workload']==job];baseline=[int(r['duration_ns'])for r in rs if r['version']=='0']
   if not baseline:continue
   for version in ['1','2']:
    values=[int(r['duration_ns'])for r in rs if r['version']==version]
    if values:ratios.append(dict(group=group,bindings=rs[0]['bindings'],workload=job,version=version,samples=len(values),native_samples=len(baseline),native_median_ns=median(baseline),compiled_median_ns=median(values),compiled_over_native=median(values)/median(baseline)))
 write(HERE/'overhead/budget-ratios.csv',ratios)
 resource_summary=[]
 for group,case,version in sorted({(r['group'],r['case'],r['version'])for r in resources}):
  rs=[r for r in resources if r['group']==group and r['case']==case and r['version']==version];item=dict(group=group,case=case,version=version,samples=len(rs),regions=rs[0]['regions'],repeat_rounds=rs[0]['repeat_rounds'])
  for column in ['completed_pairs','failed_pairs','first_errno','vmas_before','vmas_after','total_before','total_after','map_limit','vm_area_type_bytes','estimated_extra_vma_body_bytes','setup_ns','first_ns','repeat_ns','unmap_ns']:
   item[column+'_median']=median([int(r[column])for r in rs if r[column]!=''])
  item['first_ns_per_completed_pair']=median([int(r['first_ns'])/int(r['completed_pairs'])for r in rs if int(r['completed_pairs'])]);item['repeat_ns_per_pair']=median([int(r['repeat_ns'])/(int(r['regions'])*int(r['repeat_rounds']))for r in rs])if int(rs[0]['repeat_rounds'])else'';resource_summary.append(item)
 module_rows=[]
 for module in sorted({r['module']for r in entries.values()}):
  rs=[r for r in entries.values()if r['module']==module];module_rows.append(dict(module=module,installed=len(rs),newly_linked=sum(r['newly_linked']=='True'for r in rs),canonical_members=sum(r['canonical_BusyBox_member']=='True'for r in rs),native_fixed_observed=sum(r['native_fixed_calls']>0 for r in rs),compiled_fixed_observed=sum(r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs),newly_linked_observed=sum(r['newly_linked']=='True'and r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs)))
 for name,data in [('usefulness/budget-samples.csv',memory),('usefulness/budget-benefit.csv',benefit),('usefulness/budget-resource-samples.csv',resources),('usefulness/budget-resource-summary.csv',resource_summary),('usefulness/budget-observers.csv',stats),('overhead/budget-workloads.csv',work),('overhead/budget-call-spans.csv',spans),('switching/budget-requests.csv',requests),('switching/budget-loads.csv',loads),('switching/budget-disruption.csv',gaps),('safety/budget-admissions.csv',admissions),('safety/budget-checks.csv',checks),('safety/budget-completions.csv',complete),('coverage/descriptor-entry-hits.csv',list(entries.values())),('coverage/descriptor-modules.csv',module_rows)]:write(HERE/name,data)
 print(json.dumps(dict(completed=sum(r['controller_rc']==0 for r in complete),failed=sum(r['controller_rc']!=0 for r in complete),timings=len(work),entry_checks=sum(r['entry_byte_checks']for r in complete),benefit=benefit,modules=module_rows,observers=stats),indent=2))
 diagnostics=[]
 for log in sorted(raw.glob('*.log.gz')):
  try:header=json.loads(text(log).splitlines()[0])
  except (ValueError,IndexError):continue
  if 'rc'in header:diagnostics.append(dict(stage=log.stem.removesuffix('.log'),host_rc=header['rc'],raw=str(log),scope='host preparation'))
 diagnostics.append(dict(stage='pilot compiled load',host_rc=-22,raw=str(raw/'pilot/compiled-plain/controller.log.gz'),scope='libbpf type mismatch before verifier; controller rc4'))
 write(HERE/'usefulness/budget-preparation.csv',diagnostics)
if __name__=='__main__':main()
