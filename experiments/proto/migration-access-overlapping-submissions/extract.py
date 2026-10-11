#!/usr/bin/env python3
"""Reconstruct independent contributions from overlapping submissions."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('shared_word','separate_words','cleanup_before_other_completion')
PHASES=('initialized','parent_returned','closed','initial_copy','first_producer_held','second_submission','second_completion_while_held','first_completion_while_held','held_copy','first_producer_returned','second_completion_after_failure','first_completion_after_failure','between_copy','missing_first_attempt','final_read')
REPORT=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','remaining_previous','selected_offset','count_release_previous','enrolled','enrollment_previous','active_observed','published','cleanup_previous','cleanup_remaining','ownership_previous','ownership_claimed','publication_attempted','cleanup_ownership_previous','cleanup_claimed','ownership_slot','map_status')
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
  assert len(cases)==48 and len(stages)==720 and len(reports)==96
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);bias=delta+13
    state=[initial,marker,0,0,0,0,0];pending=[[0,0,0] for _ in range(3)];present=[0,0,0];hold=[0,0,0,0];caller_done=0
    ops=(0,1,3,4,0,6,0 if policy==2 else 2,0 if policy==2 else 2,4,0,2 if policy==2 else 0,2 if policy==2 else 0,4,2,5)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,actual in zip(PHASES,ops,selected):
     key=arg=flags=0
     if op==1:arg=delta
     if op==5:arg=bias
     if phase=='second_submission':arg=2;flags=int(policy==1)
     if op==2 and phase.startswith('second_completion'):key=arg=2;flags=int(policy==1)
     if phase=='missing_first_attempt':key=arg=1;flags=int(policy==1)
     obs=dict.fromkeys(REPORT,0)
     if phase=='first_producer_held':state[3]+=1;state[5]=2;hold[0]=1
     if phase=='first_producer_returned':
      hold[1]=hold[2]=caller_done=1
      if policy!=0:
       state[5]=0;state[3]-=1
       if not state[3]:state[4]=0;state[2]-=4
     if op:
      obs.update(operation=op,execution_cpu=1)
      if op==1:
       assert state[2]==0;state[0]+=arg;state[2:]=[4,1,1,0,0];pending[0]=[0,arg+2,1];present[0]=1
       obs.update(acquired=1,writes=1,published=1,publication_attempted=1,returned=state[0])
      elif op==3:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==4:
       if state[2]!=1:obs.update(returned=16,deferred=1)
       else:state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==6:
       slot=int(policy==1);obs.update(previous=state[3],enrollment_previous=state[3],enrolled=1,active_observed=1,ownership_slot=slot,ownership_previous=1,ownership_claimed=1,publication_attempted=1,published=1)
       state[3]+=1;state[5+slot]=2;present[2]=1;pending[2]=[0,delta+6,1];obs['returned']=state[3]
      elif op==2:
       c=pending[key];obs['previous']=c[2]
       if not present[key] or not c[2]:obs.update(returned=125,deferred=1)
       else:
        c[2]=0;index=c[0]//8;state[index]+=c[1];obs.update(returned=state[index],writes=1,selected_offset=c[0],remaining_previous=state[3]);state[3]-=1
        if arg:
         slot=int(policy==1 and arg==2);previous=state[5+slot];obs.update(ownership_slot=slot,cleanup_ownership_previous=previous,cleanup_claimed=int(previous==2))
         if previous==2:state[5+slot]=0
        if obs['remaining_previous']==1 and state[4]:obs.update(released=1,count_release_previous=state[2]);state[2]-=4;state[4]=0
      elif op==5:
       if state[2]!=2:obs.update(returned=16,deferred=1)
       else:obs['returned']=state[1]+arg
     event={k:v for k,v in obs.items() if k!='operation'}
     records={}
     for i in range(3):records.update({f'record{i}_present':present[i],f'offset{i}':pending[i][0],f'delta{i}':pending[i][1],f'active{i}':pending[i][2]})
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),operation=op,key=key,arg=arg,flags=flags,**event,word0=state[0],word1=state[1],version=state[2],remaining=state[3],reservation_active=state[4],submission0=state[5],submission1=state[6],**records,reached=hold[0],release=hold[1],done=hold[2],timeouts=0,caller_done=caller_done))
    final=initial+3*delta+8
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,first_delta=delta+2,failed_delta=delta+4,second_delta=delta+6,bias=bias,parent_return=initial+delta,failed_submission_return=7,second_submission_return=3,map_status=-7,cleanup_ownership_previous=0 if policy==0 else 2,cleanup_claimed=int(policy!=0),cleanup_previous=0 if policy==0 else 1 if policy==1 else 3,cleanup_remaining=1 if policy==0 else 0 if policy==1 else 2,first_return=final,second_return=initial+2*delta+6,between_copy_return=16 if policy==0 else 1,final_counter=final,final_marker=marker,final_version=5 if policy==0 else 2,final_remaining=1 if policy==0 else 0,final_active=int(policy==0),final_read=16 if policy==0 else final+bias,reservations=1,releases=int(policy!=0),source_entries=12,errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    enrollment=dict.fromkeys(REPORT,0);enrollment.update(operation=6,execution_cpu=2,returned=7,previous=1,deferred=1,enrolled=1,enrollment_previous=1,active_observed=1,ownership_previous=1,ownership_claimed=1,publication_attempted=1,cleanup_ownership_previous=0 if policy==0 else 2,cleanup_claimed=int(policy!=0),cleanup_previous=0 if policy==0 else 1 if policy==1 else 3,cleanup_remaining=1 if policy==0 else 0 if policy==1 else 2,map_status=-7,released=int(policy==1),count_release_previous=5 if policy==1 else 0)
    release=dict.fromkeys(REPORT,0);release.update(operation=7,execution_cpu=1,returned=1)
    for actor,report in enumerate((enrollment,release)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=192,overlapping_submissions=16,successful_parent_publications=16,successful_second_publications=16,failed_first_publications=16,publication_claims=32,failed_publication_cleanup_claims=0 if policy==0 else 16,failed_publication_cleanup_refusals=16 if policy==0 else 0,continuations_completed=32,continuations_rejected=16,reservations=16,releases=0 if policy==0 else 16,retained_reservations=16 if policy==0 else 0,phantom_contributions=16 if policy==0 else 0,migrations=0 if policy==0 else 16,copies_rejected=48 if policy==0 else 32,reads_rejected=16 if policy==0 else 0,changed_markers=0,missing_published_updates=0,timeouts=0,unexpected_errors=0))
  for row in cases:
   expected=int(row['initial_counter'])+int(row['parent_delta'])+int(row['first_delta'])+int(row['second_delta'])
   assert int(row['final_counter'])==expected and row['final_marker']==row['initial_marker']
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)])
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=48,stage_rows=720,actor_reports=96,source_entries=576,successful_loads=48 if mode=='compiled' else 0,overlapping_submissions=48,successful_parent_publications=48,successful_second_publications=48,failed_first_publications=48,publication_claims=96,failed_publication_cleanup_claims=32,failed_publication_cleanup_refusals=16,continuations_completed=96,continuations_rejected=48,reservations=48,releases=32,retained_reservations=16,phantom_contributions=16,migrations=32,copy_attempts=144,copies_rejected=112,reads_rejected=16,changed_markers=0,missing_published_updates=0,timeouts=0,recursion_misses=0,unexpected_errors=0))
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
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==192 and len(layouts)==48*38
 records=dict(shared_state=('word0','word1','version','remaining','reservation_active','submission0','submission1'),continuation=('offset','delta','active'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,56,1),pending=(1,4,24,2),report=(2,4,192,2),hold=(2,4,32,1))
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
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==38
 output['layouts'].extend(dict(run=a.run.name,programs=48,**dict(r)) for r in sorted(unique))
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('96 trials / 1440 snapshots / 192 reports / 1152 actual entries match; all 48 overlapping second submissions per guest publish and all 48 held first publications really fail -7; all 16 shared-word cases lose cleanup ownership and retain phantom work, while all 16 separate-word cases and 16 cleanup-before-other-completion controls release access and preserve updates; 48 stock loads admit.')
if __name__=='__main__':main()
