#!/usr/bin/env python3
"""Extract actual focused KVM memory-policy results; no guest execution."""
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

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--early',type=Path,required=True);p.add_argument('--policy',type=Path,required=True);a=p.parse_args()
 work=[];checks=[];switches=[];sources=[];identities=[];codes=[];loads=[];attempts=[];disruption=[];outputs=defaultdict(set);summaries=[]
 for experiment,raw in [('early-equality',a.early),('defer-populated',a.policy)]:
  for log in sorted(set(raw.rglob('*build*.log.gz'))|set(raw.glob('*transform*.log.gz'))|set(raw.glob('*emit*.log.gz'))):
   try:d=json.loads(text(log).splitlines()[0])
   except (ValueError,KeyError):continue
   attempts.append(dict(experiment=experiment,raw_log=str(log),rc=d['rc']))
  for summary in sorted(raw.rglob('summary.json.gz')):
   armroot=summary.parent;arm=armroot.name;group=str(armroot.parent.relative_to(raw));s=json.loads(text(summary))
   assert s['errors']==0 and int(text(armroot/'controller.rc.gz'))==0,(summary,s)
   for phase in ['before','after']:assert text(armroot/('clock-'+phase+'.gz')).strip()=='tsc'
   command=json.loads(text(armroot.parent/(arm+'-command.json.gz')))
   key=dict(experiment=experiment,group=group,arm=arm)
   summaries.append(dict(**key,functions=s['functions'],native=s['native'],errors=s['errors']))
   identities.append(dict(**key,image_sha256=command['image_sha256'],version=text(armroot/'version.gz').strip(),clock='tsc',vcpus=4,memory_mib=2048))
   for r in rows(armroot/'checks.csv.gz'):
    assert r['passed']=='1',(summary,r)
    if not r['check'].startswith('read-native'):checks.append(dict(**key,**r))
   byte_rows=rows(armroot/'entry-bytes.csv.gz');assert all(r['matched']=='1'for r in byte_rows)
   checks.append(dict(**key,check='entry-byte-matches',result=len(byte_rows),expected=len(byte_rows),passed=1))
   fault=armroot/'faulty-replacement.verifier.gz'
   if fault.exists():
    assert "invalid mem access 'scalar'"in text(fault)
    checks.append(dict(**key,check='real-memory-replacement-scalar-rejection',result=1,expected=1,passed=1))
   changes=rows(armroot/'switch.csv.gz')
   for r in changes:switches.append(dict(**key,**r))
   windows=[(int(r['begin_ns']),int(r['end_ns']))for r in changes if r['step'].startswith('loaded-switch-')]
   gaps=defaultdict(list)
   for r in rows(armroot/'heartbeat.csv.gz'):
    hi=int(r['actual_ns']);lo=hi-int(r['gap_ns']);which='overlaps-switch'if any(lo<end and hi>=begin for begin,end in windows)else'outside-switch'
    gaps[which].append(int(r['gap_ns']))
   for which,values in gaps.items():disruption.append(dict(**key,window=which,samples=len(values),median_ns=statistics.median(values),p99_ns=sorted(values)[math.ceil(len(values)*.99)-1],maximum_ns=max(values)))
   for r in rows(armroot/'loads.csv.gz'):
    if r['function']=='is_mergeable_anon_vma':assert r['rc']=='0';loads.append(dict(**key,**r))
   for r in rows(armroot/'workloads.csv.gz'):
    assert r['rc']=='0';m={}
    if r['workload']=='memory-mappings':
     m=rows(armroot/('extra-'+r['sequence']+'-memory.csv.gz'))[0]
     assert m['rounds']=='200000'and m['mprotect_calls']=='400000'and m['fork_cow_checks']=='1'
    body=text(armroot/('work-'+r['sequence']+'-'+r['workload']+'.log.gz'));outputs[r['workload']].add(body)
    work.append(dict(**key,**r,memory_duration_ns=m.get('duration_ns',''),ns_per_pair=m.get('ns_per_pair',''),vmas_before=m.get('vmas_before',''),vmas_after=m.get('vmas_after','')))
   for version,kind in [(1,'first'),(2,'second')]:
    path=armroot/('is_mergeable_anon_vma-'+kind+'.exports.csv.gz')
    if path.exists():
     r=next(r for r in rows(path)if r['function']=='is_mergeable_anon_vma');codes.append(dict(**key,version=version,jit_bytes=r['jit_bytes'],btf_id=r['btf_id']))
   spans=defaultdict(list);span_counts=defaultdict(lambda:defaultdict(int))
   for r in rows(armroot/'spans.csv.gz'):
    if r['sample']in ['0','']:
     for column in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']:span_counts[int(r['version'])][column]+=int(r[column])
    if r['ns']:spans[int(r['version'])].append(int(r['ns']))
   stat=armroot/'merge-stats.csv.gz';versions=defaultdict(lambda:defaultdict(int))
   if stat.exists():
    for r in rows(stat):
     for column,value in r.items():
      if column not in ['version','cpu']:versions[int(r['version'])][column]+=int(value)
   for v in sorted(set(versions)|set(spans)):
    vals=spans[v];d=versions[v]
    sources.append(dict(**key,version=v,**{column:d.get(column,'')for column in ['calls','read_failed','shared','unequal','shared_false','returned_true','populated_shared','populated_false']},**{'span_'+column:span_counts[v].get(column,'')for column in ['entries','total','omitted','unpaired','migrated','switched','entry_lost']},observer_recursion_misses=sum(int(r['recursion_misses'])for r in rows(armroot/'observer-misses.csv.gz')),span_samples=len(vals),span_median_ns=statistics.median(vals)if vals else'',span_p99_ns=sorted(vals)[math.ceil(len(vals)*.99)-1]if vals else''))
 for job,bodies in outputs.items():assert len(bodies)==1,(job,'fixed output differs')
 benefit=[]
 for experiment,group in sorted({(r['experiment'],r['group'])for r in work}):
  subset=[r for r in work if r['experiment']==experiment and r['group']==group and r['workload']=='memory-mappings'and r['arm'].endswith('plain')]
  byversion=defaultdict(list)
  for r in subset:byversion[int(r['version'])].append(float(r['ns_per_pair']))
  if not byversion.get(1)or not byversion.get(2):continue
  old,new=map(statistics.median,[byversion[1],byversion[2]]);native=statistics.median(byversion[0])if byversion[0]else''
  commands={v:statistics.median(int(r['duration_ns'])for r in subset if int(r['version'])==v)for v in [1,2]}
  vmas={v:','.join(sorted({r['vmas_after']for r in subset if int(r['version'])==v}))for v in [1,2]}
  benefit.append(dict(experiment=experiment,group=group,samples_old=len(byversion[1]),samples_new=len(byversion[2]),native_ns_per_pair=native,old_ns_per_pair=old,new_ns_per_pair=new,reduction_percent=100*(1-new/old),old_over_native=old/native if native else'',new_over_native=new/native if native else'',old_command_median_ns=commands[1],new_command_median_ns=commands[2],command_reduction_percent=100*(1-commands[2]/commands[1]),old_vmas_after=vmas[1],new_vmas_after=vmas[2]))
 for filename,data in [('memory-workloads.csv',work),('memory-benefit.csv',benefit),('memory-checks.csv',checks),('memory-switches.csv',switches),('memory-source.csv',sources),('memory-identity.csv',identities),('memory-code.csv',codes),('memory-loads.csv',loads),('memory-attempts.csv',attempts),('memory-disruption.csv',disruption),('memory-completions.csv',summaries)]:write(HERE/filename,data)
 print(json.dumps(dict(completions=summaries,benefit=benefit,sources=sources),indent=2))
if __name__=='__main__':main()
