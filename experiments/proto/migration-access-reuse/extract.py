#!/usr/bin/env python3
"""Independently reconstruct claims against a reused normal continuation record."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('phase_only_reuse','saved_attempt_reuse','return_before_reuse')
PHASES=('initialized','first_parent_returned','old_continuation_held','closed','cancelled','copied','return_before_reuse','second_parent_returned','old_continuation_returned','new_continuation_returned','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','running_claimed','cancel_won','count_release_previous','selected_offset','saved_phase','saved_delta')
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
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='528')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==48 and len(stages)==624 and len(reports)==96
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);second,following,bias=delta+4,delta+8,delta+13
    state=[initial,marker,0];pending=[0,0,0,0];hold=[0,0,0,0];parent_done=caller_done=0
    old_phase=9 if policy==1 else 1
    ops=(0,5,0,2,7,4,0,5,0,6,3,1,3)
    args=(0,delta,0,0,0,0,0,second,0,0,bias,following,bias)
    flags=(0,8 if policy==1 else 0,0,0,0,0,0,16 if policy==1 else 0,0,0,0,0,0)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,arg,flag,actual in zip(PHASES,ops,args,flags,selected):
     obs=dict.fromkeys(REPORT,0)
     if phase=='old_continuation_held':hold[0]=1
     if (phase=='return_before_reuse' and policy==2) or (phase=='old_continuation_returned' and policy!=2):
      hold[1]=hold[2]=1;caller_done=1
      if policy==0:
       assert pending[2]==old_phase
       state[0]+=delta+2;state[2]-=4;pending[2]=4;pending[3]=1
     if op:
      obs.update(operation=op,execution_cpu=1)
      if op==5:
       obs.update(previous=state[2],acquired=1,writes=1,selected_offset=8 if state[2]&3==2 else 0)
       state[2]+=4;index=obs['selected_offset']//8;state[index]+=arg;obs['returned']=state[index]
       pending=[8*index,arg+2,(flag&~7)|1,0];parent_done=1
      elif op==2:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==7:
       obs.update(previous=pending[2],saved_phase=pending[2],returned=pending[2],released=1,cancel_won=1,count_release_previous=state[2])
       assert pending[2]&7==1;pending[2]=(pending[2]&~7)|3;state[2]-=4
      elif op==4:
       assert state[2]==1;state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==6:
       obs.update(saved_phase=pending[2],saved_delta=pending[1],selected_offset=pending[0])
       if pending[2]&7!=1:obs.update(returned=125,deferred=1)
       else:
        obs.update(previous=pending[2],running_claimed=1,released=1,writes=1,count_release_previous=state[2])
        index=pending[0]//8;state[index]+=pending[1];obs['returned']=state[index]
        pending[2]=(pending[2]&~7)|4;pending[3]=1;state[2]-=4
      elif op==3:
       assert state[2]==2;obs['returned']=state[1]+arg
      elif op==1:
       assert state[2]==2;obs.update(previous=2,acquired=1,released=1,writes=1,count_release_previous=6,selected_offset=8)
       state[1]+=arg;obs['returned']=state[1]
     event={k:v for k,v in obs.items() if k!='operation'}
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),operation=op,arg=arg,flags=flag,**event,word0=state[0],word1=state[1],version=state[2],offset=pending[0],delta=pending[1],continuation_phase=pending[2],completed=pending[3],reached=hold[0],release=hold[1],done=hold[2],timeouts=0,parent_done=parent_done,caller_done=caller_done))
    final=initial+delta+second+(0 if policy==0 else second+2)+following
    old_return=marker+delta+2 if policy==0 else 125
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,first_delta=delta,first_continuation_delta=delta+2,second_delta=second,second_continuation_delta=second+2,following_delta=following,bias=bias,first_parent_return=initial+delta,old_continuation_return=old_return,second_parent_return=initial+delta+second,new_continuation_return=125 if policy==0 else initial+delta+2*second+2,final_counter=final,final_marker=marker+delta+2 if policy==0 else marker,final_version=2,final_read=final+bias,source_entries=11,errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    old=dict.fromkeys(REPORT,0);old.update(operation=6,execution_cpu=2,returned=old_return,previous=(1,17,3)[policy],released=int(policy==0),deferred=int(policy!=0),writes=int(policy==0),running_claimed=int(policy==0),count_release_previous=6 if policy==0 else 0,saved_phase=old_phase,saved_delta=delta+2)
    reader=dict.fromkeys(REPORT,0);reader.update(operation=3,execution_cpu=1,returned=final+bias)
    for actor,report in enumerate((old,reader)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=176,parent_returns=32,cancellations_won=16,migrations=16,held_old_entries=16,old_claims_won=16 if policy==0 else 0,old_entries_rejected=0 if policy==0 else 16,new_entries_completed=0 if policy==0 else 16,new_entries_rejected=16 if policy==0 else 0,reservations=48,releases=48,changed_markers=16 if policy==0 else 0,missing_new_counter_updates=16 if policy==0 else 0,timeouts=0,unexpected_errors=0))
  reference={r['trial']:r for r in cases if r['policy']=='return_before_reuse'}
  for r in cases:
   ref=reference[r['trial']]
   for field in ('final_counter','final_marker','final_read','old_continuation_return','new_continuation_return'):assert (r[field]!=ref[field])==(r['policy']=='phase_only_reuse'),(r,field)
   for field in ('first_parent_return','second_parent_return','final_version'):assert r[field]==ref[field]
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)])
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=48,stage_rows=624,actor_reports=96,source_entries=528,successful_loads=48 if mode=='compiled' else 0,held_old_entries=48,cancellations_won=48,migrations=48,reservations=144,releases=144,old_claims_won=16,old_entries_rejected=32,new_entries_completed=32,new_entries_rejected=16,timeouts=0,recursion_misses=0,unexpected_errors=0))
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
 assert len(output['admission'])==48
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==192 and len(layouts)==48*25
 records=dict(shared_state=('word0','word1','version'),continuation=('offset','delta','phase','completed'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,24,1),pending=(2,4,32,1),hold=(2,4,32,1),report=(2,4,112,2))
  assert len(selected)==4 and len({r['id'] for r in selected})==4 and all(int(r['id'])>0 for r in selected)
  for record,fields in records.items():
   members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
   assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
   assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
 output['maps']=[dict(run=a.run.name,**r) for r in maps]
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==25
 output['layouts']=[dict(run=a.run.name,programs=48,**dict(r)) for r in sorted(unique)]
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('96 trials / 1248 snapshots / 192 reports match; per guest 16 phase-only reused claims consume the new reservation and update the marker, 16 saved-attempt claims reject the old entry, and 16 return-before-reuse controls preserve new updates; 48 loads admit.')
if __name__=='__main__':main()
