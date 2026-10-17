#!/usr/bin/env python3
"""Compare recovery phase return after a real restoration failure."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('keep_failed_recovery_phase','return_claim_for_retry')
PHASES=('initialized','parent_returned','closed','initial_copy','producer_ready','during_preparation','before_cleanup_copy','producer_returned','first_recovery','after_failed_recovery','after_failure_copy','retry_recovery','after_retry','final_copy','recovery_after_copy','replayed_after_copy','final_read')
REPORT=('operation','execution_cpu','entry_slot','returned','previous','acquired','released','deferred','writes','remaining_previous','selected_offset','observed_delta','count_release_previous','enrolled','enrollment_previous','active_observed','published','publication_attempted','cleanup_previous','cleanup_remaining','publication_slot','payload_claim_previous','payload_claimed','restore_refused','restoration_attempted','payload_release_previous','payload_released','restoration_status','map_status')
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
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='512')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==32 and len(stages)==544 and len(reports)==64
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16;good=policy==1
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);bias=delta+13
    state=[initial,marker,0,0,0,0,0,0];payload=[[0,0,0] for _ in range(2)];bound=2;present=0;hold=[0,0,0,0];producer_done=0
    ops=(0,1,3,4,0,2,4,0,8,2,4,8,2,4,8,2,5)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,actual in zip(PHASES,ops,selected):
     key=0;flags=(7 if good else 3) if phase=='first_recovery' else 1 if op==8 else 0;arg=delta if op==1 else bias if op==5 else 0
     obs=dict.fromkeys(REPORT,0)
     if phase=='producer_ready':assert state[3:5]==[1,1];payload[0]=[0,delta+4,2];state[3]=2;state[5:]=[0,delta+2,1];hold[0]=1
     if phase=='producer_returned':hold[1]=hold[2]=producer_done=1;assert state[3]==2;state[3]=1
     if op:
      obs.update(operation=op,execution_cpu=1,entry_slot=bound)
      if op==1:
       state[0]+=arg;state[2:5]=[4,1,1];payload[0]=[0,arg+2,1];present=1;bound=0
       obs.update(acquired=1,writes=1,published=1,publication_attempted=1,returned=state[0])
      elif op==3:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==4:
       if state[2]!=1:obs.update(returned=16,deferred=1)
       else:state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==8:
       c=payload[bound];obs['previous']=obs['payload_claim_previous']=c[2]
       if c[2]!=2:obs.update(returned=125,deferred=1)
       else:
        assert state[7]==1 and state[3]==1
        obs.update(payload_claimed=1,selected_offset=state[5],observed_delta=state[6],restoration_attempted=1)
        if phase=='first_recovery':
         obs.update(returned=17,restoration_status=-17,restore_refused=1,deferred=1,payload_release_previous=3 if good else 0,payload_released=int(good));c[2]=2 if good else 3
        else:
         assert good and phase=='retry_recovery'
         obs.update(payload_release_previous=3,payload_released=1,returned=1);payload[bound]=[state[5],state[6],1];state[7]=0
      elif op==2:
       c=payload[bound];assert present;obs['previous']=c[2]
       if c[2]!=1:obs.update(deferred=1,returned=125)
       else:
        c[2]=0;state[0]+=c[1]
        obs.update(returned=state[0],writes=1,selected_offset=c[0],observed_delta=c[1],remaining_previous=state[3]);state[3]-=1
        if obs['remaining_previous']==1 and state[4]:obs.update(released=1,count_release_previous=state[2]);state[2]-=4;state[4]=0
      elif op==5:
       if state[2]==2:obs['returned']=state[1]+arg
       else:assert state[2]==5;obs.update(returned=16,deferred=1)
     records={}
     for i in range(2):records.update({f'offset{i}':payload[i][0],f'delta{i}':payload[i][1],f'active{i}':payload[i][2]})
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),key=key,arg=arg,flags=flags,**obs,word0=state[0],word1=state[1],version=state[2],remaining=state[3],reservation_active=state[4],saved_offset=state[5],saved_delta=state[6],saved_valid=state[7],binding_present=present,bound_slot=bound,spare_binding_present=0,spare_slot=2,**records,reached=hold[0],release=hold[1],done=hold[2],timeouts=0,producer_done=producer_done))
    counter=initial+delta+(delta+2 if good else 0)
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,accepted_delta=delta+2,prepared_delta=delta+4,bias=bias,parent_return=initial+delta,producer_return=17,map_status=-7,initial_restore_status=-17,first_recovery_return=17,first_recovery_previous=2,first_recovery_status=-17,first_release_previous=3 if good else 0,first_claim_returned=int(good),consumer_after_failure_return=125,consumer_after_failure_previous=2 if good else 3,after_failure_copy=16,retry_return=1 if good else 125,retry_previous=2 if good else 3,retry_restore_status=0,retry_restore_attempted=int(good),retry_release_previous=3 if good else 0,retry_released=int(good),accepted_return=counter if good else 125,accepted_previous=1 if good else 3,accepted_observed_delta=delta+2 if good else 0,accepted_remaining_previous=int(good),accepted_released=int(good),final_copy=1 if good else 16,late_recovery_return=125,late_recovery_previous=0 if good else 3,replay_return=125,replay_previous=0 if good else 3,final_counter=counter,final_marker=marker,final_version=2 if good else 5,final_remaining=int(not good),final_active=int(not good),final_payload_phase=0 if good else 3,final_saved_valid=int(not good),final_read=counter+bias if good else 16,reservations=1,releases=int(good),source_entries=16,errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    producer=dict.fromkeys(REPORT,0);producer.update(operation=6,execution_cpu=2,entry_slot=0,returned=17,previous=1,enrollment_previous=1,active_observed=1,enrolled=1,publication_attempted=1,payload_claim_previous=1,payload_claimed=1,restoration_attempted=1,restoration_status=-17,restore_refused=1,cleanup_previous=2,cleanup_remaining=1,map_status=-7,deferred=1)
    release=dict.fromkeys(REPORT,0);release.update(operation=7,execution_cpu=1,entry_slot=0,returned=1)
    for actor,report in enumerate((producer,release)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=256,failed_binding_publications=16,failed_initial_restorations=16,failed_recovery_restorations=16,failed_recovery_claims_returned=16 if good else 0,journals_preserved_after_recovery_failure=16,successful_retry_restorations=16 if good else 0,recovery_attempts=48,recoveries_failed=16,recoveries_completed=16 if good else 0,recoveries_refused=16 if good else 32,pending_count_changes_during_recovery=0,continuations_completed=16 if good else 0,continuations_refused=48 if good else 64,reservations=16,releases=16 if good else 0,migrations=16 if good else 0,copies_refused=48 if good else 64,unfinished_accepted_continuations=0 if good else 16,wrong_completed_counter_sums=0,changed_markers=0,count_underflows=0,revived_completed_claims=0,timeouts=0,unexpected_errors=0))
  for row in cases:
   expected=int(row['initial_counter'])+int(row['parent_delta'])+int(row['accepted_delta'])
   assert expected-int(row['final_counter'])==(int(row['accepted_delta']) if row['policy']==POLICIES[0] else 0)
   assert row['final_marker']==row['initial_marker']
  compared.append((cases,stages,reports))
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=32,stage_rows=544,actor_reports=64,source_entries=512,successful_loads=32 if mode=='compiled' else 0,failed_binding_publications=32,failed_initial_restorations=32,failed_recovery_restorations=32,failed_recovery_claims_returned=16,journals_preserved_after_recovery_failure=32,successful_retry_restorations=16,recovery_attempts=96,recoveries_failed=32,recoveries_completed=16,recoveries_refused=48,pending_count_changes_during_recovery=0,continuations_completed=16,continuations_refused=112,reservations=32,releases=16,migrations=16,copy_attempts=128,copies_refused=112,unfinished_accepted_continuations=16,wrong_completed_counter_sums=0,changed_markers=0,count_underflows=0,revived_completed_claims=0,timeouts=0,recursion_misses=0,unexpected_errors=0))
 native,jit=compared
 for ng,jg in zip(native,jit):
  assert len(ng)==len(jg)
  for n,j in zip(ng,jg):assert {k:v for k,v in n.items() if k!='mode'}=={k:v for k,v in j.items() if k!='mode'},(n,j)
 for n,j in zip(native[0],jit[0]):
  output['differential'].append(dict(run=a.run.name,policy=n['policy'],trial=n['trial'],native_retry_return=n['retry_return'],jit_retry_return=j['retry_return'],native_counter=n['final_counter'],jit_counter=j['final_counter'],native_remaining=n['final_remaining'],jit_remaining=j['final_remaining'],native_read=n['final_read'],jit_read=j['final_read'],counter_difference=0,same_results=1,unfinished_accepted_continuation=int(n['policy']==POLICIES[0])))
 raw=a.run/'compiled'
 for path in sorted(raw.glob('*-admission.csv.gz')):
  name=path.name.removesuffix('-admission.csv.gz');assert rows(path)==[dict(error='0')];log=text(raw/(name+'-verifier.log.gz'))
  m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000' and len(log.encode())<16*1024*1024-1
  sizes=rows(raw/(name+'-program.csv.gz'));assert len(sizes)==1 and int(sizes[0]['jit_bytes'])>0
  assert len(gzip.decompress((raw/(name+'-jit.bin.gz')).read_bytes()))==int(sizes[0]['jit_bytes'])
  assert len(gzip.decompress((raw/(name+'-translated.bin.gz')).read_bytes()))==8*int(sizes[0]['instructions'])
  assert sum(int(r['bytes']) for r in rows(raw/(name+'-lengths.csv.gz')))==int(sizes[0]['jit_bytes'])
  output['admission'].append(dict(run=a.run.name,program=name,error=0,processed=m[1],work_limit=m[2],total_states=m[3],peak_states=m[4],log_bytes=len(log.encode()),**sizes[0]))
 assert len(list(raw.glob('*-admission.csv.gz')))==32
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==160 and len(layouts)==32*44
 records=dict(shared_state=('word0','word1','version','remaining','reservation_active','saved_offset','saved_delta','saved_valid'),continuation=('offset','delta','active'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 expected=dict(state=(2,4,64,1),binding=(1,4,4,1),payload=(2,4,24,2),report=(2,4,232,2),hold=(2,4,32,1))
 for mode,group in (('compiled',maps),('native',rows(a.run/'native'/'maps.csv.gz'))):
  assert len(group)==32*(5 if mode=='compiled' else 2)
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
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==44
 output['layouts'].extend(dict(run=a.run.name,programs=32,**dict(r)) for r in sorted(unique))
 return output

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);parser.add_argument('--out',type=Path,default=HERE);a=parser.parse_args()
 output=collect(a)
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print(f'{len(output["cases"])} execution cases / {len(output["stages"])} snapshots / {len(output["reports"])} reports; {len(output["admission"])} stock admissions. Native/JIT cells match. Per guest, 16 returned recovery claims permit a correct retry; 16 retained running phases strand accepted work. All first recovery stores really fail -17, preserve the journal and change no pending count.')
if __name__=='__main__':main()
