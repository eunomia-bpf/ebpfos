#!/usr/bin/env python3
"""Reconstruct descendants enrolled before or after their group's last release."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('enroll_after_release','enroll_before_release','finish_before_copy')
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))
def equal(r,e):assert r=={k:str(v) for k,v in e.items()},(r,e)
def write(p,data):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--first',type=Path);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 output={k:[] for k in ('cases','events','summary','attempts','admission','maps','layouts')};histories=[]
 for run in ((a.first,a.run) if a.first else (a.run,)):
  compared=[]
  for mode in ('native','compiled'):
   raw=run/mode;assert text(raw/'control.rc.gz').strip()=='0'
   assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='480')]
   cases,events=[rows(raw/(name+'.csv.gz')) for name in ('cases','events')];assert len(cases)==48 and len(events)==480
   observed={(name,i):r['policy'] for name,data in (('cases',cases),('events',events)) for i,r in enumerate(data)}
   for data in (cases,events):
    for r in data:
     if r['policy']=='finish_before_close':r['policy']='finish_before_copy'
   for policy,label in enumerate(POLICIES):
    cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
    for trial,row in enumerate(cohort):
     initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);following,bias=delta+8,delta+13
     state=[initial,marker,0,0,0,0];pending=[[0,0,0],[0,0,0]]
     ops=[(1,0,delta,int(policy==1)),(3,0,0,0),(4,0,0,0),(2,0,0,2)]
     if policy==2:ops.append((2,1,0,0))
     ops.append((4,0,0,0))
     if policy!=2:ops.append((2,1,0,0))
     ops.extend(((4,0,0,0),(5,0,bias,0),(6,0,following,0),(5,0,bias,0)))
     selected=[r for r in events if (r['policy'],int(r['trial']))==(label,trial)];assert len(selected)==len(ops)==10
     reserves=releases=0
     for index,((op,key,arg,flags),actual) in enumerate(zip(ops,selected),1):
      returned=previous=acquired=released=deferred=writes=remaining_previous=selected_offset=count_release_previous=enrolled=enrollment_previous=0;word=state[2];tag=word&3;c=pending[key]
      if op in (1,6):
       assert tag in (0,2)
       previous=word;state[2]+=4;acquired=1;selected_offset=8 if tag==2 else 0
       field=selected_offset//8;state[field]+=arg;returned=state[field];writes=1
       if op==1:
        state[3:]=[1,int(bool(flags&1)),1];pending=[[selected_offset,arg+2,1],[0,0,0]]
       else:count_release_previous=state[2];state[2]-=4;released=1
      elif op==2:
       assert c[2]==1;previous=1;c[2]=0;selected_offset=c[0];field=selected_offset//8
       if flags&2 and state[4]:
        enrollment_previous=state[3];state[3]+=1;enrolled=1;pending[1]=[c[0],c[1]+2,1]
       state[field]+=c[1];returned=state[field];writes=1;remaining_previous=state[3];state[3]-=1
       if remaining_previous==1 and state[5]:state[5]=0;count_release_previous=state[2];state[2]-=4;released=1
       if flags&2 and not state[4]:
        enrollment_previous=state[3];state[3]+=1;enrolled=1;pending[1]=[c[0],c[1]+2,1]
      elif op==3:previous=returned=word;state[2]|=1
      elif op==4:
       if word!=1:returned=16;deferred=1
       else:state[0],state[1]=state[1],state[0];state[2]=2;previous=returned=1
      elif op==5:
       assert word in (0,2);returned=state[int(tag==2)]+arg
      reserves+=acquired;releases+=released
      equal(actual,dict(mode=mode,policy=label,trial=trial,step=index,operation=op,key=key,arg=arg,flags=flags,returned=returned,previous=previous,acquired=acquired,released=released,deferred=deferred,writes=writes,execution_cpu=1,remaining_previous=remaining_previous,selected_offset=selected_offset,count_release_previous=count_release_previous,enrolled=enrolled,enrollment_previous=enrollment_previous,word0=state[0],word1=state[1],version=state[2],remaining=state[3],enroll_before=state[4],reservation_active=state[5],offset0=pending[0][0],delta0=pending[0][1],active0=pending[0][2],offset1=pending[1][0],delta1=pending[1][1],active1=pending[1][2]))
     assert reserves==releases==2 and state[3]==state[5]==0 and all(c[2]==0 for c in pending)
     counter=initial+2*delta+2+(0 if policy==0 else delta+4)+following;final_marker=marker+(delta+4 if policy==0 else 0)
     equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,first_delta=delta+2,second_delta=delta+4,following_delta=following,bias=bias,parent_return=initial+delta,initial_copy_return=16,first_return=initial+2*delta+2,second_return=marker+delta+4 if policy==0 else initial+3*delta+6,early_copy_return=16 if policy==1 else 1,late_copy_return=1 if policy==1 else 16,final_counter=counter,final_marker=final_marker,final_version=2,final_remaining=0,final_read=counter+bias,reservations=2,releases=2,source_entries=10,errors=0))
    output['summary'].append(dict(run=run.name,mode=mode,policy=label,trials=16,source_entries=160,parent_returns=16,continuations_completed=32,new_descendants=16,descendants_enrolled_after_release=0 if policy==1 else 16,reservations=32,releases=32,migrations=16,copies_rejected=32,copies_with_unreserved_descendant=16 if policy==0 else 0,changed_markers=16 if policy==0 else 0,missing_descendant_updates=16 if policy==0 else 0,unexpected_errors=0))
   base={r['trial']:r for r in cases if r['policy']=='finish_before_copy'}
   for r in cases:
    ref=base[r['trial']]
    for field in ('final_counter','final_marker','final_read','second_return'):assert (r[field]!=ref[field])==(r['policy']=='enroll_after_release')
    for field in ('parent_return','first_return','final_version','final_remaining','reservations','releases'):assert r[field]==ref[field]
   compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,events)])
   for name,data in (('cases',cases),('events',events)):output[name].extend(dict(run=run.name,observed_policy=observed[name,i],**r) for i,r in enumerate(data))
   output['attempts'].append(dict(run=run.name,mode=mode,controller_rc=0,trials=48,source_entries=480,successful_loads=48 if mode=='compiled' else 0,parent_returns=48,continuations_completed=96,new_descendants=48,descendants_enrolled_after_release=32,reservations=96,releases=96,copy_attempts=144,copies_rejected=96,migrations=48,changed_markers=16,recursion_misses=0,unexpected_errors=0))
  assert compared[0]==compared[1]
  raw=run/'compiled'
  for path in sorted(raw.glob('*-admission.csv.gz')):
   name=path.name.removesuffix('-admission.csv.gz');assert rows(path)==[dict(error='0')];log=text(raw/(name+'-verifier.log.gz'))
   m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000' and len(log.encode())<16*1024*1024-1
   sizes=rows(raw/(name+'-program.csv.gz'));assert len(sizes)==1 and int(sizes[0]['jit_bytes'])>0
   assert len(gzip.decompress((raw/(name+'-jit.bin.gz')).read_bytes()))==int(sizes[0]['jit_bytes'])
   assert len(gzip.decompress((raw/(name+'-translated.bin.gz')).read_bytes()))==8*int(sizes[0]['instructions'])
   assert sum(int(r['bytes']) for r in rows(raw/(name+'-lengths.csv.gz')))==int(sizes[0]['jit_bytes'])
   output['admission'].append(dict(run=run.name,program=name,error=0,processed=m[1],work_limit=m[2],total_states=m[3],peak_states=m[4],log_bytes=len(log.encode()),**sizes[0]))
  assert len(list(raw.glob('*-admission.csv.gz')))==48
  maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==144 and len(layouts)==48*22
  records=dict(shared_state=('word0','word1','version','remaining','enroll_before','reservation_active'),continuation=('offset','delta','active'),observations=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','remaining_previous','selected_offset','count_release_previous','enrolled','enrollment_previous'))
  for program in {r['program'] for r in maps}:
   selected=[r for r in maps if r['program']==program]
   assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,48,1),pending=(2,4,24,2),report=(2,4,104,1))
   assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
   for record,fields in records.items():
    members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
    assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
    assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
  output['maps'].extend(dict(run=run.name,**r) for r in maps)
  unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==22
  output['layouts'].extend(dict(run=run.name,programs=48,**dict(r)) for r in sorted(unique))
  histories.append(compared[0])
 assert all(h==histories[0] for h in histories)
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print(f'{96*len(histories)} trials / {960*len(histories)} actual source entries match across {len(histories)} pairs; each guest has 16 unsafe late enrollments, 16 protected early enrollments and 16 finish-before-copy controls; {48*len(histories)} stock loads admit. Normalized histories agree across repetitions; original policy names are retained.')
if __name__=='__main__':main()
