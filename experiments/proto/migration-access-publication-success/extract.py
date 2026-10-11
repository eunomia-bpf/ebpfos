#!/usr/bin/env python3
"""Reconstruct publication ownership across cancellation before successful publication."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('publish_after_cancel','claim_after_cancel','claim_before_cancel')
PHASES=('initialized','parent_returned','closed','initial_copy','producer_held','cancellation_while_held','held_copy','producer_returned','first_continuation','between_copy','second_continuation','final_copy','final_read')
REPORT=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','remaining_previous','selected_offset','count_release_previous','enrolled','enrollment_previous','active_observed','published','cleanup_previous','cleanup_remaining','ownership_previous','ownership_claimed','publication_attempted','map_status')
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))
def equal(r,e):assert r=={k:str(v) for k,v in e.items()},(r,e)
def write(p,data):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 output={k:[] for k in ('cases','stages','reports','summary','attempts','admission','maps','layouts')};compared=[]
 for mode in ('native','compiled'):
  raw=a.run/mode;assert text(raw/'control.rc.gz').strip()=='0'
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='576')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==48 and len(stages)==624 and len(reports)==96
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);bias=delta+13
    state=[initial,marker,0,0,0,0];pending=[[0,0,0],[0,0,0]];present=[0,0];hold=[0,0,0,0];caller_done=0
    ops=(0,1,3,4,0,8,4,0,2,4,2,4,5)
    args=(0,delta,0,0,0,0,0,0,0,0,1,0,bias)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,arg,actual in zip(PHASES,ops,args,selected):
     key=int(phase=='second_continuation');flags=0
     obs=dict.fromkeys(REPORT,0)
     if phase=='producer_held':state[3]+=1;state[5]=2 if policy==2 else 1;hold[0]=1
     if phase=='producer_returned':
      hold[1]=hold[2]=caller_done=1
      if policy!=1:present[1]=1;pending[1]=[0,delta+4,1]
     if op:
      obs.update(operation=op,execution_cpu=1)
      if op==1:
       assert state[2]==0;state[0]+=arg;state[2:]=[4,1,1,0];pending[0]=[0,arg+2,1]
       obs.update(acquired=1,writes=1,published=1,publication_attempted=1,returned=state[0]);present[0]=1
      elif op==3:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==4:
       if state[2]!=1:obs.update(returned=16,deferred=1)
       else:state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==8:
       obs['previous']=obs['ownership_previous']=state[5]
       if state[5]!=1:obs.update(returned=125,deferred=1)
       else:
        state[5]=0;obs.update(returned=1,ownership_claimed=1,cleanup_previous=state[3],cleanup_remaining=state[3]-1);state[3]-=1
      elif op==2:
       c=pending[key];obs['previous']=c[2]
       if not present[key] or not c[2]:obs.update(returned=125,deferred=1)
       else:
        c[2]=0;index=c[0]//8;state[index]+=c[1]
        if arg==1 and state[5]==2:state[5]=0
        obs.update(returned=state[index],writes=1,selected_offset=c[0],remaining_previous=state[3]);state[3]=(state[3]-1)&((1<<64)-1)
        if obs['remaining_previous']==1 and state[4]:obs.update(released=1,count_release_previous=state[2]);state[2]-=4;state[4]=0
      elif op==5:
       if state[2]!=2:obs.update(returned=16,deferred=1)
       else:obs['returned']=state[1]+arg
     event={k:v for k,v in obs.items() if k!='operation'}
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),operation=op,key=key,arg=arg,flags=flags,**event,word0=state[0],word1=state[1],version=state[2],remaining=state[3],reservation_active=state[4],submission_active=state[5],record0_present=present[0],offset0=pending[0][0],delta0=pending[0][1],active0=pending[0][2],record1_present=present[1],offset1=pending[1][0],delta1=pending[1][1],active1=pending[1][2],reached=hold[0],release=hold[1],done=hold[2],timeouts=0,caller_done=caller_done))
    final=initial+2*delta+2+(delta+4 if policy==2 else 0)
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,first_delta=delta+2,descendant_delta=delta+4,bias=bias,parent_return=initial+delta,enrollment_return=125 if policy==1 else 2,map_status=0,cleanup_previous=0,cleanup_remaining=0,cancellation_return=125 if policy==2 else 1,first_return=initial+2*delta+2,second_return=marker+delta+4 if policy==0 else 125 if policy==1 else final,between_copy_return=16 if policy==2 else 1,final_copy_return=1 if policy==2 else 16,final_counter=final,final_marker=marker+delta+4 if policy==0 else marker,final_version=2,final_remaining=(1<<64)-1 if policy==0 else 0,final_active=0,final_read=final+bias,reservations=1,releases=1,source_entries=12,errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    enrollment=dict.fromkeys(REPORT,0);enrollment.update(operation=6,execution_cpu=2,returned=125 if policy==1 else 2,previous=1,deferred=int(policy==1),enrolled=1,enrollment_previous=1,active_observed=1,published=int(policy!=1),ownership_previous=int(policy==2),ownership_claimed=int(policy==2),publication_attempted=int(policy!=1))
    release=dict.fromkeys(REPORT,0);release.update(operation=7,execution_cpu=1,returned=1)
    for actor,report in enumerate((enrollment,release)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=192,held_submissions=16,successful_parent_publications=16,second_publication_attempts=0 if policy==1 else 16,successful_second_publications=0 if policy==1 else 16,failed_publications=0,refused_submissions=16 if policy==1 else 0,cancellations=0 if policy==2 else 16,cancellations_rejected=16 if policy==2 else 0,publication_claims=16 if policy==2 else 0,publication_claims_rejected=16 if policy==1 else 0,continuations_completed=16 if policy==1 else 32,continuations_rejected=16 if policy==1 else 0,reservations=16,releases=16,migrations=16,copies_rejected=48,count_underflows=16 if policy==0 else 0,changed_markers=16 if policy==0 else 0,missing_published_updates=16 if policy==0 else 0,timeouts=0,unexpected_errors=0))
  for row in cases:
   published=(row['policy']!='claim_after_cancel')
   expected=int(row['initial_counter'])+int(row['parent_delta'])+int(row['first_delta'])+(int(row['descendant_delta']) if published else 0)
   assert (int(row['final_counter'])!=expected)==(row['policy']=='publish_after_cancel')
   assert (row['final_marker']!=row['initial_marker'])==(row['policy']=='publish_after_cancel')
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)])
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=48,stage_rows=624,actor_reports=96,source_entries=576,successful_loads=48 if mode=='compiled' else 0,held_submissions=48,successful_parent_publications=48,second_publication_attempts=32,successful_second_publications=32,failed_publications=0,refused_submissions=16,cancellations=32,cancellations_rejected=16,publication_claims=16,publication_claims_rejected=16,continuations_completed=80,continuations_rejected=16,reservations=48,releases=48,migrations=48,copy_attempts=192,copies_rejected=144,count_underflows=16,changed_markers=16,missing_published_updates=16,timeouts=0,recursion_misses=0,unexpected_errors=0))
 assert compared[0]==compared[1]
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
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==192 and len(layouts)==48*34
 records=dict(shared_state=('word0','word1','version','remaining','reservation_active','submission_active'),continuation=('offset','delta','active'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,48,1),pending=(1,4,24,2),report=(2,4,168,2),hold=(2,4,32,1))
  assert len(selected)==4 and len({r['id'] for r in selected})==4 and all(int(r['id'])>0 for r in selected)
  for record,fields in records.items():
   members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
   assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
   assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
 output['maps'].extend(dict(run=a.run.name,mode='compiled',**r) for r in maps)
 native_maps=rows(a.run/'native'/'maps.csv.gz');assert len(native_maps)==48
 for r in native_maps:
  assert r['map']=='pending' and tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries'))==(1,4,24,2) and int(r['id'])>0
 output['maps'].extend(dict(run=a.run.name,mode='native',**r) for r in native_maps)
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==34
 output['layouts'].extend(dict(run=a.run.name,programs=48,**dict(r)) for r in sorted(unique))
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('96 trials / 1248 snapshots / 192 reports / 1152 actual entries match; all 16 publication-after-cancellation cases per guest publish real records but lose their updates, all 16 failed claims skip publication and preserve admitted updates, and all 16 publication-first claims reject cancellation and preserve both stored updates; 48 stock loads admit.')
if __name__=='__main__':main()
