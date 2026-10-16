#!/usr/bin/env python3
"""Extract current ready-set execution and memory-policy resource costs."""
import argparse,csv,gzip,json,math,statistics
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent

def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(text(p).splitlines()))
def write(p,data):
 if not data:return
 with p.open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000,p

def pct(values,p):return sorted(values)[max(0,math.ceil(len(values)*p)-1)]if values else''
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 labels={r['function']:r for r in rows(raw/'function-labels.csv.gz')}
 entries={n:dict(**r,native_attach_rc='',first_attach_rc='',second_attach_rc='',native_fixed_calls=0,first_fixed_calls=0,second_fixed_calls=0,native_concurrent_calls=0,compiled_concurrent_calls=0)for n,r in labels.items()}
 work=[];calls=[];requests=[];loads=[];disruption=[];checks=[];complete=[];resources=[];output=defaultdict(set)
 for group in ['counts','resources','resources-sized','plain','observed']:
  for armroot in sorted((raw/group).glob('*')):
   if not(armroot/'summary.json.gz').exists():continue
   arm=armroot.name;s=json.loads(text(armroot/'summary.json.gz'));key=dict(group=group,arm=arm,bindings=s['functions'])
   assert s['errors']==0 and int(text(armroot/'controller.rc.gz'))==0,(armroot,s)
   for phase in ['before','after']:assert text(armroot/('clock-'+phase+'.gz')).strip()=='tsc'
   command=json.loads(text(raw/group/(arm+'-command.json.gz')))
   complete.append(dict(**key,native=s['native'],errors=s['errors'],image_sha256=command['image_sha256'],version=text(armroot/'version.gz').strip(),clock='tsc'))
   for r in rows(armroot/'checks.csv.gz'):
    assert r['passed']=='1',(armroot,r)
    if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
   byte_rows=rows(armroot/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in byte_rows)
   checks.append(dict(**key,check='entry-byte-matches',result=len(byte_rows),expected=len(byte_rows),passed=1))
   fault=armroot/'faulty-replacement.verifier.gz'
   if fault.exists():
    assert "invalid mem access 'scalar'"in text(fault)
    checks.append(dict(**key,check='real-replacement-scalar-rejection',result=1,expected=1,passed=1))
   for r in rows(armroot/'loads.csv.gz'):loads.append(dict(**key,**r))
   switches=rows(armroot/'switch.csv.gz')
   for r in switches:requests.append(dict(**key,**r))
   windows=[(int(r['begin_ns']),int(r['end_ns']))for r in switches if r['step'].startswith('loaded-switch-')]
   gaps=defaultdict(list)
   for r in rows(armroot/'heartbeat.csv.gz'):
    end=int(r['actual_ns']);begin=end-int(r['gap_ns']);overlap=any(begin<hi and end>=lo for lo,hi in windows)
    gaps['overlaps-switch'if overlap else'outside-switch'].append(int(r['gap_ns']))
   for window,values in gaps.items():disruption.append(dict(**key,window=window,samples=len(values),median_ns=statistics.median(values),p99_ns=pct(values,.99),maximum_ns=max(values)))
   for r in rows(armroot/'workloads.csv.gz'):
    assert r['rc']=='0';work.append(dict(**key,**r));output[r['workload']].add(text(armroot/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
    if r['workload']=='memory-resources':
     for resource in rows(armroot/('resource-'+r['sequence']+'-resources.csv.gz')):
      assert resource['remaining_vmas']=='0'
      if 'vm_area_object_bytes'in resource:
       size=resource.pop('vm_area_object_bytes');extra=resource.pop('estimated_extra_vma_bytes')
       resource['vm_area_type_bytes']=size if int(size)else'';resource['estimated_extra_vma_body_bytes']=extra if int(size)else''
       resource['size_source']='sysfs unavailable'if not int(size)else'sysfs object size'
      else:resource['size_source']='guest BTF'
      resources.append(dict(**key,sequence=r['sequence'],version=r['version'],**resource))
   if group=='counts':
    native=arm.startswith('native')
    for r in rows(armroot/'count-attachments.csv.gz'):
     assert r['rc']=='0';which='native'if native else'first'if r['version']=='1'else'second';entries[r['function']][which+'_attach_rc']=r['rc']
    for r in rows(armroot/'hits.csv.gz'):
     count=int(r['entries']);which='native'if native else'first'if r['version']=='1'else'second'
     if r['phase']=='2':entries[r['function']][which+'_fixed_calls']+=count
     if r['phase']=='1':entries[r['function']]['native_concurrent_calls'if native else'compiled_concurrent_calls']+=count
   spans=defaultdict(list);exclusions=defaultdict(lambda:defaultdict(int))
   for r in rows(armroot/'spans.csv.gz'):
    pair=r['function'],r['version']
    if r['ns']:spans[pair].append(int(r['ns']))
    if r['sample']in ['0','']:
     for k in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']:exclusions[pair][k]+=int(r[k])
   for (name,version),values in spans.items():
    calls.append(dict(**key,function=name,version=version,**exclusions[name,version],samples=len(values),median_ns=statistics.median(values),p95_ns=pct(values,.95),p99_ns=pct(values,.99),maximum_ns=max(values)))
 for job,bodies in output.items():assert len(bodies)==1,(job,'fixed outputs differ')
 module_rows=[]
 for module in sorted({r['module']for r in entries.values()}):
  rs=[r for r in entries.values()if r['module']==module]
  module_rows.append(dict(module=module,installed=len(rs),new_arrivals=sum(int(r['new_arrival'])for r in rs),canonical_members=sum(r['canonical_BusyBox_member']=='True'for r in rs),native_fixed_observed=sum(r['native_fixed_calls']>0 for r in rs),compiled_fixed_observed=sum(r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs),new_arrivals_observed=sum(int(r['new_arrival'])and r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs)))
 kind_rows=[]
 for census in rows(raw/'scheduler-census.csv.gz'):
  rs=[r for r in entries.values()if r['module']=='kernel/sched'and r['kind']==census['kind']]
  kind_rows.append(dict(kind=census['kind'],source_functions=census['functions'],wk_compiled=census['compiled'],wk_own_body_admitted=census['admitted'],wk_closure_complete=census['closure_complete'],installed=len(rs),native_fixed_observed=sum(r['native_fixed_calls']>0 for r in rs),compiled_fixed_observed=sum(r['first_fixed_calls']+r['second_fixed_calls']>0 for r in rs)))
 ratios=[]
 for group in sorted({r['group']for r in work}):
  for job in sorted({r['workload']for r in work}):
   rs=[r for r in work if r['group']==group and r['workload']==job];baseline=[int(r['duration_ns'])for r in rs if r['version']=='0']
   if not baseline:continue
   native=statistics.median(baseline)
   for version in ['1','2']:
    values=[int(r['duration_ns'])for r in rs if r['version']==version]
    if values:ratios.append(dict(group=group,bindings=rs[0]['bindings'],workload=job,version=version,samples=len(values),native_samples=len(baseline),native_median_ns=native,compiled_median_ns=statistics.median(values),compiled_over_native=statistics.median(values)/native))
 resource_summary=[]
 for group,case,version in sorted({(r['group'],r['case'],r['version'])for r in resources}):
  rs=[r for r in resources if r['group']==group and r['case']==case and r['version']==version]
  item=dict(group=group,case=case,version=version,samples=len(rs),regions=rs[0]['regions'],repeat_rounds=rs[0]['repeat_rounds'])
  for column in ['completed_pairs','failed_pairs','first_errno','first_failed_region','vmas_before','vmas_after','map_limit','vm_area_type_bytes','estimated_extra_vma_body_bytes','setup_ns','first_ns','repeat_ns','unmap_ns','restored_map_limit']:
   values=[int(r[column])for r in rs if r[column]!=''];item[column+'_median']=statistics.median(values)if values else''
  item['first_ns_per_completed_pair']=statistics.median(int(r['first_ns'])/int(r['completed_pairs'])for r in rs if int(r['completed_pairs']))
  item['repeat_ns_per_pair']=statistics.median(int(r['repeat_ns'])/(int(r['regions'])*int(r['repeat_rounds']))for r in rs)if int(rs[0]['repeat_rounds'])else''
  resource_summary.append(item)
 for name,data in [('coverage/union-entry-hits.csv',list(entries.values())),('coverage/union-modules.csv',module_rows),('coverage/union-kinds.csv',kind_rows),('overhead/union-workloads.csv',work),('overhead/union-ratios.csv',ratios),('overhead/union-call-spans.csv',calls),('switching/union-requests.csv',requests),('switching/union-loads.csv',loads),('switching/union-disruption.csv',disruption),('safety/union-checks.csv',checks),('safety/union-completions.csv',complete),('usefulness/resource-samples.csv',resources),('usefulness/resource-summary.csv',resource_summary)]:write(HERE/name,data)
 print(json.dumps(dict(completed=len(complete),modules=module_rows,kinds=kind_rows,ratios=ratios,calls=calls,resource_summary=resource_summary),indent=2))
if __name__=='__main__':main()
