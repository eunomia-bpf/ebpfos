#!/usr/bin/env python3
"""Read candidate retirement, live leases and later kernel program-ID removal."""
import argparse,csv,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write
from runtime.link.pipeline import check_plan

def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))
def replies(run):return[json.loads(r)for r in gzip.decompress((run/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/crash_analyze.py'),'--raw',str(a.raw/'observed'),'--out',str(a.out/'observed'),'--effect-trials','--inverse-failures','--memory-unmap'],check=True)
 lifetimes=[];retirements=[];refusals=[];boot=[];checks=[];deltas=[]
 for phase in ['immediate-observed','immediate-bare','observed','bare']:
  run=a.raw/phase/'final';plan=read(run/'plan.json.gz');check_plan(plan,run)
  assert read(a.raw/phase/'run-result.json.gz')['rc']==0
  sequence=replies(run);requests=[json.loads(r)for r in gzip.decompress((run/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  assert len(sequence)==len(requests)
  keep=phase.endswith('observed');initial=phase.startswith('immediate-')
  assert bool(plan['sessions'][0]['environment'])==keep
  for arm in ['native','compiled']:
   cmd=read(run/(arm+'-command.json.gz'));assert '-enable-kvm'in cmd['argv']
   assert gzip.decompress((run/arm/'launch.rc.gz').read_bytes()).strip()==b'0'
   boot.append(dict(phase=phase,arm=arm,accepted_lifetime_readback=not initial,image_sha256=cmd['image_sha256']))
   barrier=table(run/arm/'controller-unlink.csv.gz');assert len(barrier)==8 and all(r['errors']=='0'for r in barrier)
   for file,count in [('mutable-0.csv',65),('mutable-1.csv',62),('unmap-0.csv',15),('unmap-1.csv',15),('locks.csv',4),('crash.csv',4),('inverse-0.csv',17),('inverse-1.csv',17)]:
    local=table(run/arm/(file+'.gz'));assert len(local)==count and all(r['errors']=='0'for r in local),(phase,file)
    checks.append(dict(phase=phase,arm=arm,file=file,checks=count,errors=0))
   for group in [0,1]:
    effect=table(run/arm/f'effects-{group}.csv.gz');assert all(r['errors']=='0'and r['rc']==r['expected']for r in effect)
  states=[(i,r)for i,r in enumerate(sequence)if'programs'in r];assert len(states)==5
  before,live,drained,fresh,final=[r for _,r in states]
  def valid_programs(row,n):
   values=row['programs'];assert len(values)==n and len({r['program_id']for r in values})==n
   assert all(r['program_id']>0 for r in values);return values
  assert all(r['resident']and r['lookup_errno']==0 for r in valid_programs(before,4))
  assert all(not r['resident']and r['lookup_errno']==0 for r in valid_programs(live,4))
  assert all(not r['resident']and r['lookup_errno']==(0 if initial else-2)for r in valid_programs(drained,4))
  assert [r['candidate']for r in valid_programs(fresh,6)]==list(range(6))
  assert all(r['resident']==(r['candidate']>=4)for r in fresh['programs'])
  assert all(r['lookup_errno']==(-2 if r['candidate']<4 and not initial else 0)for r in fresh['programs'])
  assert all(not r['resident']and r['lookup_errno']==(0 if initial and r['candidate']<4 else-2)for r in valid_programs(final,6))
  for (index,row),label in zip(states,['before','live_workers','after_join','fresh_reload','final']):
   assert [r['program_id']for r in row['programs'][:4]]==[r['program_id']for r in before['programs']]
   if not initial:assert row['lifetime_polls']>=1
   lifetimes.extend(dict(phase=phase,point=label,command=index,polls=row.get('lifetime_polls',''),**r)for r in row['programs'])
  release=[(i,r)for i,r in enumerate(sequence)if r['op']=='retire']
  assert len(release)==7 and [r['errno']for _,r in release]==[-125,-125,-125,0,0,-125,0]
  assert len(release[3][1]['retired'])==4 and len(release[-1][1]['retired'])==2
  assert {r['candidate']for r in release[3][1]['retired']}==set(range(4))
  assert {r['candidate']for r in release[-1][1]['retired']}=={4,5}
  assert release[3][1]['detached_observers']==0 # observed keeps probes; bare has none
  assert release[4][1]['retired']==[]and release[4][1]['detached_observers']==(4 if keep else 0)
  assert release[-1][1]['detached_observers']==(2 if keep else 0)
  for index,row in release:
   retirements.append(dict(phase=phase,command=index,errno=row['errno'],retired=json.dumps(row['retired']),detached_observers=row['detached_observers']))
   if row['errno']:
    assert not row['retired']and not row['detached_observers']and all(not r['applied']for r in row['functions'])
    refusals.extend(dict(phase=phase,command=index,**r)for r in row['functions'])
  stale=[r for request,r in zip(requests,sequence)if'candidates'in request];assert len(stale)==2
  assert all(r['errno']==-125 and not r['active']and all(f['reason']=='invalid_resident_candidate'for f in r['functions'])for r in stale)
  offers=[r for r in sequence if r['op']=='offer_view'];joins=[r for r in sequence if r['op']=='join'];assert len(offers)==len(joins)==1
  assert offers[0]['offered_view']==dict(history=0,bindings=[])and joins[0]['children_drained']
  assert sequence[-1]['active']==[]and sequence[-1]['history_depth']==0
  if keep:
   counts=[r['counts']for r in sequence if'counts'in r];assert len(counts)==2
   before_counts={(r['function'],r['version']):r['calls']for r in counts[0]}
   after_counts={(r['function'],r['version']):r['calls']for r in counts[1]};assert set(before_counts)==set(after_counts)
   for key,value in before_counts.items():
    delta=after_counts[key]-value;assert delta>0;deltas.append(dict(phase=phase,function=key[0],version=key[1],after_retirement_calls=delta))
  else:
   assert not any('counts'in r for r in sequence)
   assert not(run/'compiled/session-0/sample-attachments.csv.gz').exists()
 for name,data in [('lifetimes',lifetimes),('retirements',retirements),('refusals',refusals),('boots',boot),('checks',checks),('post-retirement-calls',deltas)]:write(a.out/(name+'.csv'),data)
 observed=rows(a.out/'observed/summary.csv')[0];assert observed['compiled_calls']=='306'and observed['CLI_calls']=='131'
 write(a.out/'summary.csv',[dict(KVM_boots=8,final_lifetime_boots=4,immediate_only_boots=4,retired_roots_per_compiled_guest=6,old_roots_pinned_by_running_groups=4,released_root_IDs_per_final_compiled_guest=6,
  observed_workload_calls=306,observed_CLI_calls=131,post_retirement_calls=sum(r['after_retirement_calls']for r in deltas if r['phase']=='observed'),new_names=0,actual_exports=2,per_call_cost='unmeasured',full_PoCs_5_6='unaccepted')])
 controls=gzip.decompress((a.raw/'host-controls.log.gz').read_bytes()).decode();assert 'Ran 80 tests'in controls and 'OK (skipped=1)'in controls
 write(a.out/'host-controls.csv',[dict(cases=80,passed=79,skipped=1)])
 write(a.out/'headline.csv',[read(a.raw/'headline-before.json.gz')])
 write(a.out/'compatibility.csv',[
  dict(obligation='representation',checked='same live image and unchanged source object layouts;fresh current-image admissions',limit='no layout migration'),
  dict(obligation='synchronization and lock order',checked='both writers remain held/retrying during controller history drain and retirement;native-equal tables',limit='Linux/SQLite still implement VM and file locks;bounded schedule'),
  dict(obligation='ownership and lifetimes',checked='active/history retirement refuses;live groups pin four roots after resident FDs close;all six IDs become ENOENT after later drain/release',limit='ID removal observes reference exhaustion,not physical JIT-page reclamation'),
  dict(obligation='callbacks',checked='removable observer references detached explicitly;final reports retained',limit='queued compiled callback replacement untested'),
  dict(obligation='in-flight calls',checked='two process groups finish actual database work using inherited views after producer retirement',limit='no deliberately suspended compiled kernel frame or remote retargeting'),
  dict(obligation='migration',checked='layouts unchanged',limit='unexercised'),
  dict(obligation='rollback',checked='exact prior bindings protected;three controller rollbacks;fresh candidates get new handles;stale handles refuse',limit='SQL shared-write undo remains native;runtime resource journal is bootstrap C')])
 for q in a.out.rglob('*.csv'):assert q.stat().st_size<=1000000
 print(json.dumps(rows(a.out/'summary.csv')[0]))
if __name__=='__main__':main()
