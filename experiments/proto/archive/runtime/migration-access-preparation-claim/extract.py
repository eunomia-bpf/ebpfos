#!/usr/bin/env python3
"""Compare ownership before payload preparation with a refused late claim."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('claim_before_preparation','claim_after_consumption','distinct_payload')
PHASES=('initialized','parent_returned','closed','initial_copy','producer_ready','before_consume_copy','during_preparation','before_cleanup_copy','producer_returned','after_cleanup','final_copy','replayed_after_copy','final_read')
REPORT=('operation','execution_cpu','entry_slot','returned','previous','acquired','released','deferred','writes','remaining_previous','selected_offset','observed_delta','count_release_previous','enrolled','enrollment_previous','active_observed','published','publication_attempted','cleanup_previous','cleanup_remaining','publication_slot','payload_claim_previous','payload_claimed','restore_refused','restoration_attempted','restoration_status','map_status')
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))
def equal(r,e):assert r=={k:str(v) for k,v in e.items()},(r,e)
def write(p,data):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000

def collect(a):
 output={k:[] for k in ('cases','stages','reports','summary','attempts','differential','admission','maps','layouts')};compared=[]
 for mode in ('native','compiled'):
  raw=a.run/mode;assert text(raw/'control.rc.gz').strip()=='0'
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='576')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==48 and len(stages)==624 and len(reports)==96
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   early=policy==0;late=policy==1
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);bias=delta+13
    state=[initial,marker,0,0,0];payload=[[0,0,0] for _ in range(2)];bound=2;present=0;hold=[0,0,0,0];producer_done=0
    ops=(0,1,3,4,0,4,2,4,0,2,4,2,5)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,actual in zip(PHASES,ops,selected):
     key=arg=flags=0
     if op==1:arg=delta
     if op==5:arg=bias
     obs=dict.fromkeys(REPORT,0)
     if phase=='producer_ready':
      assert state[3:]==[1,1] and bound==0
      payload[1 if policy==2 else 0]=[0,delta+4,2 if early else 1];state[3]=2;hold[0]=1
     if phase=='producer_returned':
      hold[1]=hold[2]=producer_done=1
      if early:payload[0]=[0,delta+2,1]
      previous=state[3];state[3]-=1
      if previous==1:assert state[4]==1 and state[2]==5;state[4]=0;state[2]=1
     if op:
      obs.update(operation=op,execution_cpu=1,entry_slot=bound)
      if op==1:
       state[0]+=arg;state[2:]=[4,1,1];payload[0]=[0,arg+2,1];present=1;bound=0
       obs.update(acquired=1,writes=1,published=1,publication_attempted=1,returned=state[0])
      elif op==3:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==4:
       if state[2]!=1:obs.update(returned=16,deferred=1)
       else:state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==2:
       c=payload[bound];assert present;obs['previous']=c[2]
       if c[2]!=1:obs.update(deferred=1,returned=125)
       else:
        c[2]=0;state[0]+=c[1]
        obs.update(returned=state[0],writes=1,selected_offset=c[0],observed_delta=c[1],remaining_previous=state[3]);state[3]-=1
        if obs['remaining_previous']==1 and state[4]:obs.update(released=1,count_release_previous=state[2]);state[2]-=4;state[4]=0
      elif op==5:assert state[2]==2;obs['returned']=state[1]+arg
     records={}
     for i in range(2):records.update({f'offset{i}':payload[i][0],f'delta{i}':payload[i][1],f'active{i}':payload[i][2]})
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),key=key,arg=arg,flags=flags,**obs,word0=state[0],word1=state[1],version=state[2],remaining=state[3],reservation_active=state[4],binding_present=present,bound_slot=bound,spare_binding_present=0,spare_slot=2,**records,reached=hold[0],release=hold[1],done=hold[2],timeouts=0,producer_done=producer_done))
    consumed_delta=delta+(4 if late else 2);counter=initial+delta+consumed_delta
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,accepted_delta=delta+2,prepared_delta=delta+4,bias=bias,parent_return=initial+delta,during_return=125 if early else counter,during_previous=2 if early else 1,during_observed_delta=0 if early else consumed_delta,during_writes=int(not early),during_remaining_previous=0 if early else 2,during_released=0,failed_publish_return=7,failed_map_status=-7,payload_claim_previous=int(early),payload_claimed=int(early),restore_refused=int(late),cleanup_previous=2 if early else 1,cleanup_remaining=int(early),restoration_attempted=int(early),restoration_status=0,cleanup_released=int(not early),after_return=counter if early else 125,after_previous=int(early),after_observed_delta=delta+2 if early else 0,after_writes=int(early),after_remaining_previous=int(early),after_released=int(early),before_cleanup_copy=16,final_copy=1,replay_return=125,replay_previous=0,replay_writes=0,replay_remaining_previous=0,replay_released=0,final_counter=counter,final_marker=marker,final_version=2,final_remaining=0,final_active=0,final_read=counter+bias,reservations=1,releases=1,source_entries=12,errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    failed=dict.fromkeys(REPORT,0);failed.update(operation=6,execution_cpu=2,entry_slot=0,returned=7,previous=1,enrolled=1,enrollment_previous=1,active_observed=1,publication_attempted=1,publication_slot=int(policy==2),map_status=-7,deferred=1,payload_claim_previous=int(early),payload_claimed=int(early),restore_refused=int(late),cleanup_previous=2 if early else 1,cleanup_remaining=int(early),restoration_attempted=int(early),released=int(not early),count_release_previous=0 if early else 5)
    release=dict.fromkeys(REPORT,0);release.update(operation=7,execution_cpu=1,entry_slot=0,returned=1)
    for actor,report in enumerate((failed,release)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=192,count_reservations=16,successful_publications=16,failed_binding_publications=16,failed_contributions_removed=16,payload_claim_attempts=16 if policy!=2 else 0,payload_claim_successes=16 if early else 0,payload_restorations=16 if early else 0,restores_refused=16 if late else 0,held_failures=16,continuations_completed=16,continuations_refused=32,reservations=16,releases=16,migrations=16,copies_refused=48,changed_accepted_delta=16 if late else 0,wrong_counter_sums=16 if late else 0,revived_completed_claims=0,count_underflows=0,changed_markers=0,timeouts=0,unexpected_errors=0))
  for row in cases:
   expected=int(row['initial_counter'])+sum(int(row[k]) for k in ('parent_delta','accepted_delta'))
   assert int(row['final_counter'])-expected==(2 if row['policy']==POLICIES[1] else 0)
   assert row['final_marker']==row['initial_marker'] and row['final_remaining']=='0'
  compared.append((cases,stages,reports))
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=48,stage_rows=624,actor_reports=96,source_entries=576,successful_loads=48 if mode=='compiled' else 0,count_reservations=48,successful_publications=48,failed_binding_publications=48,failed_contributions_removed=48,payload_claim_attempts=32,payload_claim_successes=16,payload_restorations=16,restores_refused=16,held_failures=48,continuations_completed=48,continuations_refused=96,reservations=48,releases=48,migrations=48,copy_attempts=192,copies_refused=144,changed_accepted_delta=16,wrong_counter_sums=16,revived_completed_claims=0,count_underflows=0,changed_markers=0,timeouts=0,recursion_misses=0,unexpected_errors=0))
 native,jit=compared
 for ng,jg in zip(native,jit):
  assert len(ng)==len(jg)
  for n,j in zip(ng,jg):assert {k:v for k,v in n.items() if k!='mode'}=={k:v for k,v in j.items() if k!='mode'},(n,j)
 for n,j in zip(native[0],jit[0]):
  output['differential'].append(dict(run=a.run.name,policy=n['policy'],trial=n['trial'],native_during_return=n['during_return'],jit_during_return=j['during_return'],native_after_return=n['after_return'],jit_after_return=j['after_return'],native_counter=n['final_counter'],jit_counter=j['final_counter'],counter_difference=0,same_results=1,wrong_counter_sum=int(n['policy']==POLICIES[1])))
 raw=a.run/'compiled'
 for path in sorted(raw.glob('*-admission.csv.gz')):
  name=path.name.removesuffix('-admission.csv.gz');assert rows(path)==[dict(error='0')];log=text(raw/(name+'-verifier.log.gz'))
  m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000' and len(log.encode())<16*1024*1024-1
  sizes=rows(raw/(name+'-program.csv.gz'));assert len(sizes)==1 and int(sizes[0]['jit_bytes'])>0
  assert len(gzip.decompress((raw/(name+'-jit.bin.gz')).read_bytes()))==int(sizes[0]['jit_bytes'])
  assert len(gzip.decompress((raw/(name+'-translated.bin.gz')).read_bytes()))==8*int(sizes[0]['instructions'])
  assert sum(int(r['bytes']) for r in rows(raw/(name+'-lengths.csv.gz')))==int(sizes[0]['jit_bytes'])
  output['admission'].append(dict(run=a.run.name,program=name,error=0,processed=m[1],work_limit=m[2],total_states=m[3],peak_states=m[4],log_bytes=len(log.encode()),**sizes[0]))
 assert len(list(raw.glob('*-admission.csv.gz')))==48
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==240 and len(layouts)==48*39
 records=dict(shared_state=('word0','word1','version','remaining','reservation_active'),continuation=('offset','delta','active'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 expected=dict(state=(2,4,40,1),binding=(1,4,4,1),payload=(2,4,24,2),report=(2,4,216,2),hold=(2,4,32,1))
 for mode,group in (('compiled',maps),('native',rows(a.run/'native'/'maps.csv.gz'))):
  assert len(group)==48*(5 if mode=='compiled' else 2)
  for program in {r['program'] for r in group}:
   selected=[r for r in group if r['program']==program]
   assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==(expected if mode=='compiled' else {k:expected[k] for k in ('binding','payload')})
   assert all(r['map_flags']=='0' and int(r['id'])>0 for r in selected) and len({r['id'] for r in selected})==len(selected)
   if mode=='compiled':
    for record,fields in records.items():
     members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
     assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
     assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
  output['maps'].extend(dict(run=a.run.name,mode=mode,**r) for r in group)
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==39
 output['layouts'].extend(dict(run=a.run.name,programs=48,**dict(r)) for r in sorted(unique))
 return output

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);parser.add_argument('--out',type=Path,default=HERE);a=parser.parse_args()
 output=collect(a)
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print(f'{len(output["cases"])} execution cases / {len(output["stages"])} snapshots / {len(output["reports"])} reports; {len(output["admission"])} stock admissions. All native/JIT cells match; 16 early claims exclude consumption and preserve the sum, 16 refused late claims avoid replay but retain a wrong increment, 16 distinct-slot controls preserve the sum. Each guest retains 48 real -7 binding failures.')
if __name__=='__main__':main()
