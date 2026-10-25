#!/usr/bin/env python3
"""Read actual evolving-credential phases through the shared task pipeline."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.process.task_cohort import collect
from runtime.link.named_cohort import write,rows

def negative_case(run,out):
 def read(arm,name):return gzip.decompress((run/arm/(name+'.gz')).read_bytes())
 records=[]
 result=json.loads(gzip.decompress((run.parent/(run.name+'-result.json.gz')).read_bytes()))
 assert result['returncode']==1
 for group in range(2):
  native=list(csv.DictReader(read('native',f'cooperative-{group}.csv').decode().splitlines()))
  compiled=list(csv.DictReader(read('compiled',f'cooperative-{group}.csv').decode().splitlines()))
  assert [int(r['phase'])for r in native]==list(range(7))
  assert [int(r['phase'])for r in compiled]==[0,1,2]
  replies=[json.loads(line)for line in read('compiled',f'session-{group}/commands.jsonl').splitlines()]
  bad=[r for r in replies if r['op']=='offer_view'and r['errno']==-71]
  assert len(bad)==1 and bad[0]['delivered']is True and bad[0]['acknowledged']is False
  join=next(r for r in replies if r['op']=='join')
  assert join['errno']==-10 and join['children_drained']is True and join['wait_status']==512
  lifecycle=list(csv.reader(read('compiled',f'session-{group}/workload-lifecycle.csv').decode().splitlines()))
  assert any(r[0]=='descendant-reaped'and r[2]=='1024'for r in lifecycle)
  assert lifecycle[-1][0]=='children-empty'
  rollback=[r for r in replies if r['op']=='rollback']
  assert len(rollback)==2 and all(r['errno']==0 for r in rollback)and rollback[-1]['active']==[]
  records.append(dict(group=group,native_complete_phases=len(native),compiled_complete_phases=len(compiled),last_updated_groups=compiled[-1]['groups'],last_updated_base=compiled[-1]['base'],common_pipeline_returncode=1,offer_errno=bad[0]['errno'],offer_delivered=True,offer_acknowledged=False,join_errno=join['errno'],children_drained=True,leader_exit_status=join['wait_status'],client_exit_status=1024,producer_final_native=True))
 write(out/'stale-snapshot.csv',records)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['run','out']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--negative',type=Path)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);_,metrics=collect(a.run,a.out/'live')
 def table(arm,name):return list(csv.DictReader(gzip.decompress((a.run/arm/(name+'.gz')).read_bytes()).decode().splitlines()))
 workers=[];overlaps=[];objects=[];byarm={};effects=[];retained=[]
 for arm in ['native','compiled']:
  groups=[]
  for group in range(2):
   data=table(arm,f'cooperative-{group}.csv');assert len(data)==7
   assert len({r['pid']for r in data})==1
   for phase,r in enumerate(data):
    count=(17 if group else 0)if phase in [2,3]else 4097
    base=0 if phase<2 else(200000 if phase<4 else 300000 if phase==4 else 400000)+group*10000
    assert int(r['phase'])==phase and r['errors']==r['begin_errno']==r['finish_errno']=='0'
    assert int(r['groups'])==count and int(r['base'])==base
    assert int(r['credential_update'])==int(phase in [2,4,5]) and r['refused_update']==r['credential_update']
    assert int(r['digest'])>0 and int(r['elapsed_ns'])==int(r['end_ns'])-int(r['begin_ns'])>0
    assert int(r['selected_index'])==([0,1,2,1,3,2,0][phase]if arm=='compiled'else -1)
    workers.append(dict(arm=arm,**r))
   for before,after in [(2,3),(5,6)]:
    x,y=data[before],data[after]
    assert x['groups']==y['groups']and x['base']==y['base']and x['digest']==y['digest']
    effects.append(dict(arm=arm,group=group,trial_phase=before,restored_phase=after,credential_count=x['groups'],base=x['base'],digest=x['digest'],equal=True))
   groups.append(data)
   child=table(arm,f'retained-{group}.csv');assert len(child)==7
   assert len({r['pid']for r in child})==1 and child[0]['pid']!=data[0]['pid']
   assert [int(r['phase'])for r in child]==list(range(7))
   assert all(r['groups']=='4097'and r['errors']=='0'and int(r['digest'])>0 for r in child)
   assert len({r['digest']for r in child})==1
   retained.extend(dict(arm=arm,group=group,**r)for r in child)
  assert groups[0][0]['pid']!=groups[1][0]['pid'];byarm[arm]=groups
  for phase in range(7):
   x,y=groups[0][phase],groups[1][phase];overlap=min(int(x['end_ns']),int(y['end_ns']))-max(int(x['begin_ns']),int(y['begin_ns']))
   if phase in [1,5]:assert overlap>0,(arm,phase,overlap)
   different=arm=='compiled'and phase in [1,2,3,5]
   overlaps.append(dict(arm=arm,phase=phase,requests=int(x['requests'])+int(y['requests']),overlap_ns=overlap,different_algorithms_selected=different,concurrent_different_algorithms=different and overlap>0))
 for group in range(2):
  pid=byarm['compiled'][group][0]['pid'];data=[r for r in table('compiled',f'session-{group}/object-identities.csv')if r['pid']==pid]
  for version in ['1','2']:
   found={r['tag']:r['address']for r in data if r['version']==version};assert set(found)=={'1','2','3','4','5'}
   assert all(int(v)>0 for v in found.values())
   assert found['1']!=found['4']
   if version=='1':assert found['2']!=found['5']
  objects.extend(dict(group=group,**r)for r in data)
 assert len({r['address']for r in objects if r['version']=='1'and r['tag']=='4'})==1
 assert len({r['address']for r in objects if r['version']=='1'and r['tag']=='5'})==2
 assert len({r['address']for r in objects if r['tag']=='3'})==1
 write(a.out/'workers.csv',workers);write(a.out/'overlap.csv',overlaps);write(a.out/'objects.csv',objects);write(a.out/'preserved-effects.csv',effects)
 write(a.out/'retained-credentials.csv',retained)
 write(a.out/'summary.csv',[dict(**metrics,requests_per_guest=sum(r['requests']for r in overlaps if r['arm']=='compiled'),persistent_services=2,retained_children_per_guest=2,successful_credential_updates_per_guest=6,refused_credential_updates_per_guest=6,post_update_code_rollbacks_per_guest=4,checked_effect_transitions=len(effects),initial_shared_group_objects=1,new_names=0,benefit_claim='unmeasured;closed usefulness result unchanged')]);print(json.dumps(metrics))
 if a.negative:negative_case(a.negative,a.out)
if __name__=='__main__':main()
