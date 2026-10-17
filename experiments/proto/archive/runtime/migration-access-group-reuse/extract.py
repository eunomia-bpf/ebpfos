#!/usr/bin/env python3
"""Check a saved enrollment comparison against a completed and reused group."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('count_only','count_and_group','return_before_reuse')
PHASES=('initialized','parent_returned','closed','initial_copy','producer_held','early_producer_returned','old_first_continuation','old_held_continuation','between_groups_copy','new_parent_returned','late_producer_returned','new_group_copy','new_first_continuation','new_between_copy','late_held_continuation','final_read')
REPORT=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','remaining_previous','selected_offset','count_release_previous','enrolled','enrollment_previous','active_observed','published','publication_attempted','group_observed','group_created','map_status')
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
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='624')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==48 and len(stages)==768 and len(reports)==96
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);bias=delta+13
    state=[initial,marker,0,0,0,0];pending=[[0,0,0] for _ in range(2)];present=[0,0];hold=[0,0,0,0];caller_done=0
    ops=(0,1,3,4,0,0,2,2 if policy==2 else 0,4,1,0,4,2,4,0 if policy==2 else 2,5)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,actual in zip(PHASES,ops,selected):
     key=arg=flags=0
     if op==1:arg=delta+10 if phase=='new_parent_returned' else delta;flags=int(policy!=0)
     if op==5:arg=bias
     if (phase=='old_held_continuation' and policy==2) or (phase=='late_held_continuation' and policy!=2):key=1
     obs=dict.fromkeys(REPORT,0)
     if phase=='producer_held':hold[0]=1
     if (phase=='early_producer_returned' and policy==2) or (phase=='late_producer_returned' and policy!=2):
      hold[1]=hold[2]=caller_done=1
      if policy!=1:state[3]+=1;present[1]=1;pending[1]=[0,delta+4,1]
     if op:
      obs.update(operation=op,execution_cpu=1)
      if op==1:
       previous=state[2];assert previous in (0,2);index=1 if previous==2 else 0
       state[index]+=arg;state[2]+=4;state[5]+=1;state[3]=((state[5]<<8) if policy else 0)+1;state[4]=1;pending[0]=[8*index,arg+2,1];present[0]=1
       obs.update(previous=previous,acquired=1,writes=1,published=1,publication_attempted=1,selected_offset=8*index,group_created=state[5],returned=state[index])
      elif op==3:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==4:
       if state[2]!=1:obs.update(returned=16,deferred=1)
       else:state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==2:
       c=pending[key];obs['previous']=c[2]
       if not present[key] or not c[2]:obs.update(returned=125,deferred=1)
       else:
        c[2]=0;index=c[0]//8;state[index]+=c[1];obs.update(returned=state[index],writes=1,selected_offset=c[0],remaining_previous=state[3]);state[3]-=1
        if (obs['remaining_previous']&255)==1 and state[4]:obs.update(released=1,count_release_previous=state[2]);state[2]-=4;state[4]=0
      elif op==5:
       if state[2]!=2:obs.update(returned=16,deferred=1)
       else:obs['returned']=state[1]+arg
     event={k:v for k,v in obs.items() if k!='operation'};records={}
     for i in range(2):records.update({f'record{i}_present':present[i],f'offset{i}':pending[i][0],f'delta{i}':pending[i][1],f'active{i}':pending[i][2]})
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),operation=op,key=key,arg=arg,flags=flags,**event,word0=state[0],word1=state[1],version=state[2],remaining=state[3],reservation_active=state[4],group_attempt=state[5],**records,reached=hold[0],release=hold[1],done=hold[2],timeouts=0,caller_done=caller_done))
    final=initial+4*delta+24+(delta+4 if policy==2 else 0)
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,first_delta=delta+2,held_delta=delta+4,new_parent_delta=delta+10,new_first_delta=delta+12,bias=bias,parent_return=initial+delta,new_parent_return=initial+3*delta+12+(delta+4 if policy==2 else 0),held_submission_return=11 if policy==1 else 2,publication_attempted=int(policy!=1),published=int(policy!=1),comparison_previous=1 if policy==0 else (513 if policy==1 else 257),comparison_expected=257 if policy else 1,group_observed=1,old_first_return=initial+2*delta+2,old_held_return=initial+3*delta+6 if policy==2 else 0,new_first_return=final,late_held_return=0 if policy==2 else (125 if policy==1 else marker+delta+4),between_groups_copy_return=1,new_group_copy_return=16,new_between_copy_return=16,final_counter=final,final_marker=marker+delta+4 if policy==0 else marker,final_version=2,final_remaining=512 if policy else 0,final_pending=0,final_active=0,final_group=2,final_read=final+bias,reservations=2,releases=2,source_entries=13,errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    enrollment=dict.fromkeys(REPORT,0);enrollment.update(operation=6,execution_cpu=2,returned=11 if policy==1 else 2,previous=1 if policy==0 else (513 if policy==1 else 257),deferred=int(policy==1),enrolled=int(policy!=1),enrollment_previous=257 if policy else 1,active_observed=1,publication_attempted=int(policy!=1),published=int(policy!=1),group_observed=1)
    release=dict.fromkeys(REPORT,0);release.update(operation=7,execution_cpu=1,returned=1)
    for actor,report in enumerate((enrollment,release)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=208,completed_original_groups=16,reused_groups=16,saved_count_matches=16 if policy!=1 else 0,enrollments_refused=16 if policy==1 else 0,successful_parent_publications=32,successful_held_publications=0 if policy==1 else 16,continuations_completed=32 if policy==1 else 48,continuations_refused=16 if policy==1 else 0,reservations=32,releases=32,migrations=16,copies_refused=48,final_nonzero_pending=0,count_underflows=0,changed_markers=16 if policy==0 else 0,missing_published_updates=16 if policy==0 else 0,timeouts=0,unexpected_errors=0))
  for row in cases:
   expected=int(row['initial_counter'])+int(row['parent_delta'])+int(row['first_delta'])+int(row['new_parent_delta'])+int(row['new_first_delta'])+(int(row['held_delta']) if row['policy']!='count_and_group' else 0)
   assert (int(row['final_counter'])!=expected)==(row['policy']=='count_only')
   assert (row['final_marker']!=row['initial_marker'])==(row['policy']=='count_only')
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)])
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=48,stage_rows=768,actor_reports=96,source_entries=624,successful_loads=48 if mode=='compiled' else 0,completed_original_groups=48,reused_groups=48,saved_count_matches=32,enrollments_refused=16,successful_parent_publications=96,successful_held_publications=32,failed_publications=0,continuations_completed=128,continuations_refused=16,reservations=96,releases=96,migrations=48,copy_attempts=192,copies_refused=144,final_nonzero_pending=0,count_underflows=0,changed_markers=16,missing_published_updates=16,timeouts=0,recursion_misses=0,unexpected_errors=0))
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
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==192 and len(layouts)==48*32
 records=dict(shared_state=('word0','word1','version','remaining','reservation_active','group_attempt'),continuation=('offset','delta','active'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,48,1),pending=(1,4,24,2),report=(2,4,152,2),hold=(2,4,32,1))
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
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==32
 output['layouts'].extend(dict(run=a.run.name,programs=48,**dict(r)) for r in sorted(unique))
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('96 native/JIT trials / 1536 snapshots / 192 reports / 1248 actual entries match; 16 count-only comparisons per guest join a reused group and update the wrong field; 16 group-bound comparisons reject the old producer and 16 return-before-reuse controls preserve accepted updates; 48 stock loads admit.')
if __name__=='__main__':main()
