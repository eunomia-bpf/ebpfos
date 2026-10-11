#!/usr/bin/env python3
"""Check actual pending records at an eight-bit reservation-count boundary."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('no_copy','wrap_copy','reject_full','drain_first')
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
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='2088')]
  cases,events=[rows(raw/(name+'.csv.gz')) for name in ('cases','events')];assert len(cases)==16 and len(events)==2088
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==4
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*trial;bias=delta+13;admitted=63 if policy==2 else 64
    state=[initial,marker,0];pending=[[0,0,0] for _ in range(64)]
    ops=[(1,key,delta+key%4,int(policy==2)) for key in range(64)]
    if policy==3:ops.extend((2,key,0,0) for key in range(admitted))
    if policy:ops.append((3,0,0,0))
    if policy in (1,2):ops.append((4,0,0,0))
    if policy!=3:ops.extend((2,key,0,0) for key in range(admitted))
    if policy in (2,3):ops.append((4,0,0,0))
    ops.append((5,0,bias,0))
    selected=[r for r in events if (r['policy'],int(r['trial']))==(label,trial)];assert len(selected)==len(ops)
    snapshots={};reserves=releases=0
    for index,((op,key,arg,flags),actual) in enumerate(zip(ops,selected),1):
     returned=previous=acquired=released=deferred=writes=0;word=state[2];tag=word&3;c=pending[key]
     if op==1:
      assert tag==0
      if flags and word&252==252:returned=75;deferred=1
      else:
       previous=word;state[2]=(word+4)&255;acquired=1;c[:]=[0,arg+2,1]
       state[0]+=arg;returned=state[0];writes=1
     elif op==2:
      assert c[2]==1 and c[0]==0
      state[0]+=c[1];returned=state[0];writes=1;c[2]=0;previous=word;state[2]=(word-4)&255;released=1
     elif op==3:previous=returned=word;state[2]|=1
     elif op==4:
      if word!=1:returned=16;deferred=1
      else:state[0],state[1]=state[1],state[0];state[2]=2;previous=returned=1
     elif op==5:
      assert word in (0,2);returned=state[int(tag==2)]+arg
     reserves+=acquired;releases+=released
     equal(actual,dict(mode=mode,policy=label,trial=trial,step=index,operation=op,key=key,arg=arg,flags=flags,returned=returned,previous=previous,acquired=acquired,released=released,deferred=deferred,writes=writes,execution_cpu=1,word0=state[0],word1=state[1],version=state[2],offset=c[0],delta=c[1],active=c[2]))
     if index==64:
      snapshots['reserved']=(state.copy(),sum(c[2] for c in pending))
     early_index=64+(admitted if policy==3 else 0)+int(bool(policy))+int(policy in (1,2))
     if index==early_index:snapshots['early']=state.copy()
    assert reserves==releases==admitted and all(c[2]==0 for c in pending)
    first=sum(delta+key%4 for key in range(admitted));second=first+2*admitted
    counter=initial+first+(0 if policy==1 else second);final_marker=marker+(second if policy==1 else 0)
    reserved,active=snapshots['reserved'];early=snapshots['early']
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,base_delta=delta,bias=bias,parents_attempted=64,parents_admitted=admitted,overflow_rejections=int(policy==2),reserved_word=reserved[2],active_records_at_boundary=active,closed_return=252 if policy==2 else 0,early_copy_return=1 if policy==1 else 16 if policy==2 else 0,early_word0=early[0],early_word1=early[1],early_version=early[2],late_copy_return=int(policy in (2,3)),continuations_completed=admitted,final_counter=counter,final_marker=final_marker,final_version=2 if policy else 0,final_read=counter+bias,reservations=admitted,releases=admitted,source_entries=len(ops),errors=0))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=4,parent_attempts=256,parents_admitted=252 if policy==2 else 256,overflow_rejections=4 if policy==2 else 0,zero_count_with_pending_records=0 if policy==2 else 4,early_copies_with_pending_records=4 if policy==1 else 0,copy_rejections=4 if policy==2 else 0,continuations_completed=252 if policy==2 else 256,reservations=252 if policy==2 else 256,releases=252 if policy==2 else 256,wrong_markers=4 if policy==1 else 0,missing_counter_updates=256 if policy==1 else 0,source_entries=516 if policy==0 else 524,unexpected_errors=0))
  base={r['trial']:r for r in cases if r['policy']=='no_copy'}
  for r in cases:
   ref=base[r['trial']]
   assert (r['final_marker']!=ref['final_marker'])==(r['policy']=='wrap_copy')
   for field in ('final_counter','final_read'):assert (r[field]!=ref[field])==(r['policy'] in ('wrap_copy','reject_full'))
   if r['policy']=='reject_full':
    last_delta=int(r['base_delta'])+3;assert int(ref['final_counter'])-int(r['final_counter'])==2*last_delta+2
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,events)])
  for name,data in (('cases',cases),('events',events)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=16,source_entries=2088,successful_loads=16 if mode=='compiled' else 0,parent_attempts=1024,parents_admitted=1020,overflow_rejections=4,continuations_completed=1020,reservations=1020,releases=1020,copy_attempts=16,copies_rejected=4,migrations=12,recursion_misses=0,unexpected_errors=0))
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
 assert len(output['admission'])==16
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==48 and len(layouts)==16*14
 records=dict(shared_state=('word0','word1','version'),continuation=('offset','delta','active'),observations=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes'))
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,24,1),pending=(2,4,24,64),report=(2,4,64,1))
  assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
  for record,fields in records.items():
   members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
   assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
   assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
 output['maps']=[dict(run=a.run.name,**r) for r in maps]
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==14
 output['layouts']=[dict(run=a.run.name,programs=16,**dict(r)) for r in sorted(unique)]
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('32 trials / 4176 actual source entries match; per guest 4 wrapping-copy cases change the marker through 64 pending continuations each, 4 capacity guards reject reservation 64 and defer copying until 63 finish, and 4 drain-first controls preserve all updates; 16 loads admit.')
if __name__=='__main__':main()
