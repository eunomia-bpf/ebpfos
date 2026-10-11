#!/usr/bin/env python3
"""Check a shared reservation after a real partial continuation-group submission."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('one_child','keep_failed_child','release_group','drop_failed_child')
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))
def equal(r,e):assert r=={k:str(v) for k,v in e.items()},(r,e)
def write(p,data):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 output={k:[] for k in ('cases','events','summary','attempts','admission','maps','layouts')};compared=[]
 for mode in ('native','compiled'):
  raw=a.run/mode;assert text(raw/'control.rc.gz').strip()=='0'
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='384')]
  cases,events=[rows(raw/(name+'.csv.gz')) for name in ('cases','events')];assert len(cases)==64 and len(events)==384
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);bias=delta+13
    state=[initial,marker,0,0,0];record=None;reserves=releases=0
    flags=(0,1,7,5)[policy]
    ops=[(1,0,delta,flags),(3,0,0,0),(4,0,0,0),(2,0,0,0),(4,0,0,0),(5,0,bias,0)]
    selected=[r for r in events if (r['policy'],int(r['trial']))==(label,trial)];assert len(selected)==6
    for index,((op,key,arg,flags),actual) in enumerate(zip(ops,selected),1):
     returned=previous=acquired=released=deferred=writes=map_status=published=remaining_previous=count_release_previous=0;word=state[2]
     if op==1:
      assert word==0;previous=word;state[2]+=4;acquired=1;state[3:]=[2 if flags&1 else 1,1]
      assert record is None;record=[0,arg+2,1];published=1;state[0]+=arg;returned=state[0];writes=1
      if flags&1:
       map_status=-7;returned=7;deferred=1
       if flags&4:remaining_previous=state[3];state[3]-=1
       if flags&2:state[4]=0;count_release_previous=state[2];state[2]-=4;released=1
      boundary=state.copy()
     elif op==3:previous=returned=word;state[2]|=1
     elif op==4:
      if word!=1:returned=16;deferred=1
      else:state[0],state[1]=state[1],state[0];state[2]=2;previous=returned=1
     elif op==2:
      assert record is not None and record[2]==1 and record[0]==0
      state[0]+=record[1];returned=state[0];writes=1;record[2]=0;remaining_previous=state[3];state[3]-=1
      if remaining_previous==1 and state[4]==1:state[4]=0;count_release_previous=state[2];state[2]-=4;released=1
     elif op==5:
      if word not in (0,2):returned=16;deferred=1
      else:returned=state[int(word==2)]+arg
     reserves+=acquired;releases+=released
     equal(actual,dict(mode=mode,policy=label,trial=trial,step=index,operation=op,key=key,arg=arg,flags=flags,returned=returned,previous=previous,acquired=acquired,released=released,deferred=deferred,writes=writes,execution_cpu=1,map_status=map_status,published=published,remaining_previous=remaining_previous,count_release_previous=count_release_previous,word0=state[0],word1=state[1],version=state[2],remaining=state[3],reservation_active=state[4],record0_present=1,offset0=record[0],delta0=record[1],active0=record[2],record1_present=0,offset1=0,delta1=0,active1=0))
    counter=initial+delta+(0 if policy==2 else delta+2);final_marker=marker+(delta+2 if policy==2 else 0)
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,delta=delta,bias=bias,parent_return=7 if policy else initial+delta,map_status=-7 if policy else 0,published=1,after_failure_version=boundary[2],after_failure_remaining=boundary[3],after_failure_active=boundary[4],early_copy_return=1 if policy==2 else 16,continuation_return=marker+delta+2 if policy==2 else initial+2*delta+2,late_copy_return=16 if policy in (1,2) else 1,final_counter=counter,final_marker=final_marker,final_version=5 if policy==1 else 2,final_remaining=1 if policy==1 else 0,final_active=1 if policy==1 else 0,final_read=16 if policy==1 else counter+bias,reservations=reserves,releases=releases,source_entries=6,errors=0))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=96,published_records=16,real_publication_failures=16 if policy else 0,failed_child_contributions_removed=16 if policy in (2,3) else 0,groups_released_on_failure=16 if policy==2 else 0,continuations_completed=16,early_copy_rejections=0 if policy==2 else 16,late_copy_rejections=16 if policy in (1,2) else 0,migrations=0 if policy==1 else 16,reads_rejected=16 if policy==1 else 0,reservations=16,releases=0 if policy==1 else 16,leaked_reservations=16 if policy==1 else 0,phantom_remaining_children=16 if policy==1 else 0,changed_markers=16 if policy==2 else 0,missing_counter_updates=16 if policy==2 else 0,unexpected_errors=0))
  base={r['trial']:r for r in cases if r['policy']=='one_child'}
  for r in cases:
   ref=base[r['trial']]
   for field in ('continuation_return','final_counter','final_marker'):assert (r[field]!=ref[field])==(r['policy']=='release_group')
   assert (r['final_version']!=ref['final_version'])==(r['policy']=='keep_failed_child')
   assert (r['final_read']!=ref['final_read'])==(r['policy'] in ('keep_failed_child','release_group'))
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,events)])
  for name,data in (('cases',cases),('events',events)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=64,source_entries=384,successful_loads=64 if mode=='compiled' else 0,published_records=64,real_publication_failures=48,continuations_completed=64,reservations=64,releases=48,leaked_reservations=16,copy_attempts=128,copies_rejected=80,migrations=48,reads_rejected=16,changed_markers=16,recursion_misses=0,unexpected_errors=0))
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
 assert len(output['admission'])==64
 layouts=rows(raw/'layouts.csv.gz');assert len(layouts)==64*20
 records=dict(shared_state=('word0','word1','version','remaining','reservation_active'),continuation=('offset','delta','active'),observations=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','map_status','published','remaining_previous','count_release_previous'))
 for mode in ('native','compiled'):
  maps=rows(a.run/mode/'maps.csv.gz');assert len(maps)==(64 if mode=='native' else 192)
  for program in {r['program'] for r in maps}:
   selected=[r for r in maps if r['program']==program]
   expected=dict(pending=(1,4,24,1))
   if mode=='compiled':expected.update(state=(2,4,40,1),report=(2,4,96,1))
   assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==expected
   assert len(selected)==len(expected) and len({r['id'] for r in selected})==len(expected) and all(int(r['id'])>0 for r in selected)
   if mode=='compiled':
    for record,fields in records.items():
     members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
     assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
     assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
  output['maps'].extend(dict(run=a.run.name,mode=mode,**r) for r in maps)
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==20
 output['layouts']=[dict(run=a.run.name,programs=64,**dict(r)) for r in sorted(unique)]
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('128 trials / 768 entries match; per guest 48 real sibling publications fail -7, 16 retained failed-child contributions block copying, 16 whole-group releases cause wrong-field updates, and 16 failed-child-only cleanups preserve the first child; 64 stock loads admit.')
if __name__=='__main__':main()
