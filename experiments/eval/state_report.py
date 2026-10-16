#!/usr/bin/env python3
"""Extract state-stratified real-entry memory spans and separate ordinary costs."""
import argparse,gzip,json,re
from collections import defaultdict
from pathlib import Path
from budget_report import text,rows,write,median,percentile
HERE=Path(__file__).resolve().parent
RELATIONS=['both-null','target-null','source-null','shared-populated','unequal-populated']
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--prefix',default='state');a=p.parse_args();raw=a.raw
 completed=[];admissions=[];checks=[];jobs=[];memory=[];spans=[];exclusions=[];switches=[];loads=[];gaps=[];misses=[];outputs=defaultdict(set)
 for command_path in sorted(raw.rglob('*-command.json.gz')):
  arm=command_path.name.removesuffix('-command.json.gz');root=command_path.parent/arm
  group=str(command_path.parent.relative_to(raw));key=dict(group=group,arm=arm)
  if not(root/'summary.json.gz').exists():
   completed.append(dict(**key,status='incomplete',controller_rc='',errors='',entry_checks=0));continue
  summary=json.loads(text(root/'summary.json.gz'));rc=int(text(root/'controller.rc.gz'));ok=rc==0 and summary['errors']==0
  entry=rows(root/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in entry)
  completed.append(dict(**key,status='complete'if ok else'controller-failed',controller_rc=rc,errors=summary['errors'],entry_checks=len(entry)))
  assert [text(root/('clock-'+phase+'.gz')).strip()for phase in ['before','after']]==['tsc','tsc']
  for r in rows(root/'checks.csv.gz'):
   if ok:assert r['passed']=='1',(root,r)
   if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
  if not ok:continue
  for r in rows(root/'workloads.csv.gz'):
   assert r['rc']=='0';jobs.append(dict(**key,**r));outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
   if r['workload']=='memory-mappings':
    values=rows(root/('extra-'+r['sequence']+'-memory.csv.gz'));assert len(values)==1 and values[0]['fork_cow_checks']=='1'
    memory.append(dict(**key,sequence=r['sequence'],version=r['version'],**values[0]))
  if not summary['native']:
   for version,label in [('1','first'),('2','second')]:
    stem='is_mergeable_anon_vma-'+label;export=next(r for r in rows(root/(stem+'.exports.csv.gz'))if r['function']=='is_mergeable_anon_vma')
    match=re.search(r'processed (\d+) insns \(limit (\d+)\)',text(root/(stem+'.verifier.gz')));assert match
    admissions.append(dict(**key,version=version,root_jit_bytes=export['jit_bytes'],processed_instructions=match[1],instruction_limit=match[2]))
   assert "invalid mem access 'scalar'"in text(root/'faulty-replacement.verifier.gz')
  observers=rows(root/'observer-misses.csv.gz');misses.append(dict(**key,programs=len(observers),recursion_misses=sum(int(r['recursion_misses'])for r in observers)))
  aggregate=defaultdict(lambda:defaultdict(int))
  for r in rows(root/'spans.csv.gz'):
   if r['sample']in ['0','']:
    for field in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']:aggregate[r['version']][field]+=int(r[field])
  for version,values in aggregate.items():exclusions.append(dict(**key,version=version,**values))
  states=root/'state-spans.csv.gz'
  if states.exists():
   buckets=defaultdict(list);totals=defaultdict(int);omitted=defaultdict(int);by_version=defaultdict(int)
   for r in rows(states):
    identity=r['version'],int(r['relation']),r['merge_next'],r['returned_true'];buckets[identity].append(int(r['ns']))
    if r['sample']=='0':totals[identity]+=int(r['total']);omitted[identity]+=int(r['omitted'])
   for (version,relation,direction,result),values in sorted(buckets.items()):
    identity=version,relation,direction,result
    if relation in [0,3]and version in ['0','1']:assert result=='1'
    spans.append(dict(**key,version=version,relation=RELATIONS[relation],merge_next=direction,returned_true=result,calls=totals[identity],samples=len(values),reservoir_replacements=omitted[identity],minimum_ns=min(values),median_ns=median(values),p95_ns=percentile(values,.95),p99_ns=percentile(values,.99),maximum_ns=max(values)))
    by_version[version]+=totals[identity]
   for version,values in aggregate.items():assert by_version[version]==values['total'],(root,version,values,by_version)
  loads.extend(dict(**key,**r)for r in rows(root/'loads.csv.gz'))
  switch=rows(root/'switch.csv.gz');switches.extend(dict(**key,**r)for r in switch)
  windows=[(int(r['begin_ns']),int(r['end_ns']))for r in switch if r['step'].startswith('loaded-switch-')];intervals=defaultdict(list)
  for r in rows(root/'heartbeat.csv.gz'):
   end=int(r['actual_ns']);begin=end-int(r['gap_ns']);intervals['overlaps-switch'if any(begin<hi and end>=lo for lo,hi in windows)else'outside-switch'].append(int(r['gap_ns']))
  for window,values in intervals.items():gaps.append(dict(**key,window=window,samples=len(values),median_ns=median(values),p99_ns=percentile(values,.99),maximum_ns=max(values)))
 for job,bodies in outputs.items():assert len(bodies)==1,(job,'outputs differ')
 comparisons=[]
 for group in sorted({r['group']for r in spans}):
  baseline={(r['relation'],r['merge_next'],r['returned_true']):r for r in spans if r['group']==group and r['version']=='0'}
  for r in spans:
   if r['group']!=group or r['version']!='1'or r['relation']not in ['both-null','shared-populated']:continue
   b=baseline.get((r['relation'],r['merge_next'],r['returned_true']))
   if b:comparisons.append(dict(group=group,relation=r['relation'],merge_next=r['merge_next'],returned_true=r['returned_true'],native_calls=b['calls'],compiled_calls=r['calls'],native_samples=b['samples'],compiled_samples=r['samples'],native_median_ns=b['median_ns'],compiled_median_ns=r['median_ns'],median_difference_ns=r['median_ns']-b['median_ns'],native_p99_ns=b['p99_ns'],compiled_p99_ns=r['p99_ns']))
 benefit=[]
 for group in sorted({r['group']for r in memory}):
  rs=[r for r in memory if r['group']==group];v={version:[float(r['ns_per_pair'])for r in rs if r['version']==version]for version in ['0','1','2']}
  benefit.append(dict(group=group,native_samples=len(v['0']),old_samples=len(v['1']),new_samples=len(v['2']),native_ns_per_pair=median(v['0']),old_ns_per_pair=median(v['1']),new_ns_per_pair=median(v['2']),new_over_old=median(v['2'])/median(v['1'])if v['1']and v['2']else''))
 coverage=[dict(group=r['group'],arm=r['arm'],function='is_mergeable_anon_vma',version=r['version'],fixed_memory_calls=r['entries'],paired_spans=r['total'])for r in exclusions]
 for name,data in [('overhead/state-spans.csv',spans),('overhead/state-comparisons.csv',comparisons),('overhead/state-exclusions.csv',exclusions),('overhead/state-workloads.csv',jobs),('coverage/state-calls.csv',coverage),('coverage/state-observer-misses.csv',misses),('safety/state-checks.csv',checks),('safety/state-admissions.csv',admissions),('safety/state-completions.csv',completed),('switching/state-requests.csv',switches),('switching/state-loads.csv',loads),('switching/state-disruption.csv',gaps),('usefulness/state-memory.csv',memory),('usefulness/state-benefit.csv',benefit)]:write(HERE/name.replace('/state-','/'+a.prefix+'-'),data)
 print(json.dumps(dict(completions=completed,workloads=len(jobs),comparisons=comparisons,exclusions=exclusions,benefit=benefit),indent=2))
if __name__=='__main__':main()
