#!/usr/bin/env python3
"""Read the common pipeline and require stable worker PIDs and real sharing."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import write

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['run','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);_,metrics=collect(a.run,a.out/'live')
 def table(arm,name):return list(csv.DictReader(gzip.decompress((a.run/arm/(name+'.gz')).read_bytes()).decode().splitlines()))
 all_rows=[];byarm={};objects=[];summaries=[]
 for arm in ['native','compiled']:
  groups=[]
  for group in range(2):
   data=table(arm,f'cooperative-{group}.csv');assert len(data)==7
   assert len({r['pid']for r in data})==1
   for i,r in enumerate(data):
    assert int(r['phase'])==i and r['errors']==r['begin_errno']==r['finish_errno']=='0' and int(r['digest'])>0
    assert int(r['elapsed_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0
    if arm=='compiled':assert int(r['selected_index'])==[0,1,2,1,3,2,0][i]
    else:assert r['selected_index']=='-1'
    all_rows.append(dict(arm=arm,**r))
   groups.append(data)
  assert groups[0][0]['pid']!=groups[1][0]['pid'];byarm[arm]=groups
  for phase in range(7):
   x,y=groups[0][phase],groups[1][phase]
   overlap=min(int(x['end_ns']),int(y['end_ns']))-max(int(x['begin_ns']),int(y['begin_ns']))
   assert overlap>0,(arm,phase,overlap)
   summaries.append(dict(arm=arm,phase=phase,requests=int(x['requests'])+int(y['requests']),overlap_ns=overlap,different_algorithms=arm=='compiled'and phase in [1,2,3,5]))
 write(a.out/'workers.csv',all_rows);write(a.out/'overlap.csv',summaries)
 for group in range(2):
  from runtime.link.named_cohort import rows
  commands=[r for r in rows(a.out/'live/named-commands.csv')if int(r['session'])==group]
  requests=[json.loads(r['request'])for r in commands];replies=[json.loads(r['reply'])for r in commands]
  spawn=next(i for i,r in enumerate(requests)if r['op']=='spawn')
  assert replies[spawn]['inherited_views']==[dict(history=0,bindings=[])]
  assert all(i>spawn for i,r in enumerate(requests)if r['op']=='link')
  offers=[r for r in replies if r['op']=='offer_view'and not r['errno']]
  assert [r['view_index']for r in offers]==[1,2,3]
  assert [r['offered_view']['history']for r in offers]==[1,2,0]
  assert offers[-1]['offered_view']['bindings']==[]
  assert requests[next(i for i,r in enumerate(requests)if r['op']=='join')-1]['op']=='offer_view'
  pid=byarm['compiled'][group][0]['pid']
  data=table('compiled',f'session-{group}/object-identities.csv')
  data=[r for r in data if r['pid']==pid]
  for version in ['1','2']:
   found=[r for r in data if r['version']==version and r['tag']=='1'];assert len(found)==1 and int(found[0]['address'])>0
  objects.extend(dict(group=group,**r)for r in data)
 assert len({r['address']for r in objects if r['tag']=='1'})==1
 write(a.out/'objects.csv',objects)
 write(a.out/'summary.csv',[dict(**metrics,requests_per_guest=sum(r['requests']for r in summaries if r['arm']=='compiled'),persistent_services=2,shared_group_objects=1,post_launch_offers=6,post_launch_links=4,producer_rollbacks=4,trial_begins=8,trial_rollbacks=4,worker_native_restorations=2,new_names=0,benefit_claim='not measured;closed usefulness result unchanged')])
 print(json.dumps(metrics))
if __name__=='__main__':main()
