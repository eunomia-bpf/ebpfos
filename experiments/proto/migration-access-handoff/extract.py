#!/usr/bin/env python3
"""Independently check every ordered operation and compare separate KVM guests."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('no_migration','release_then_acquire','transfer_reservation','continue_before_close')
PHASES=('initialized','parent','early_close','early_external','early_copy','continuation','late_close','late_external','copy','following_read','following_write','final_read')
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))
def equal(r,e):assert r=={k:str(v) for k,v in e.items()},(r,e)
def write(p,data):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000

def check(mode,raw,first=False):
 cases=rows(raw/'cases.csv.gz');stages=rows(raw/'stages.csv.gz')
 assert len(cases)==64 and len(stages)==768
 assert rows(raw/'verdict.csv.gz')==[dict(failures='48' if first else '0',recursion_misses='0',source_entries='480')]
 assert text(raw/'control.rc.gz').strip()==('10' if first else '0')
 for policy,label in enumerate(POLICIES):
  cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
  for trial,row in enumerate(cohort):
   initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);following,bias=delta+4,delta+13
   state=[initial,marker,0];pending=[0,0,0,0];entries=0;parent_done=0
   ops=(0,5,2 if policy in (1,2) else 0,1 if policy in (1,2) else 0,4 if policy==2 else 0,6,2 if policy==3 else 0,1 if policy==3 else 0,4 if policy else 0,3,1,3)
   args=(0,delta,0,99,0,0,0,99,0,bias,following,bias)
   selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
   assert [r['phase'] for r in selected]==list(PHASES)
   for phase,op,arg,actual in zip(PHASES,ops,args,selected):
    previous=acquired=released=deferred=writes=returned=0;transfer=int(phase=='parent' and policy in (0,2))
    if op:
     entries+=1;word=state[2];tag=word&3
     if op==2:previous=word;state[2]=word|1;returned=word
     elif op==4:
      if word!=1:deferred=1;returned=16
      else:state[0],state[1]=state[1],state[0];state[2]=2;previous=returned=1
     elif op==3:
      assert word in (0,2);returned=state[int(tag==2)]+arg
     else:
      owns=op==6 and bool(pending[2])
      if not owns and tag not in (0,2):deferred=1;returned=16
      else:
       if not owns:state[2]+=4;acquired=1;previous=word
       if op==5:pending=[8 if tag==2 else 0,arg+2,transfer,0]
       index=pending[0]//8 if op==6 else int(tag==2)
       state[index]+=pending[1] if op==6 else arg;returned=state[index];writes=1
       if op==6:pending[2]=0;pending[3]=1
       if op!=5 or not transfer:previous=state[2];state[2]-=4;released=1
     if op==5:parent_done=1
    equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),operation=op,arg=arg,transfer=transfer,execution_cpu=int(bool(op)),returned=returned,previous=previous,acquired=acquired,released=released,deferred=deferred,writes=writes,word0=state[0],word1=state[1],version=state[2],offset=pending[0],delta=pending[1],token=pending[2],completed=pending[3],parent_done=parent_done))
   final=initial+delta+(0 if policy==1 else delta+2)+following
   equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,delta=delta,continuation_delta=delta+2,following_delta=following,bias=bias,parent_return=initial+delta,continuation_return=16 if policy==1 else initial+2*delta+2,continuation_completed=int(policy!=1),final_counter=final,final_marker=marker,final_version=2 if policy else 0,final_read=final+bias,source_entries=9 if policy==2 else 8 if policy else 5,errors=int(first and policy!=0)))
 return cases,stages

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--first',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 output={k:[] for k in ('cases','stages','summary','attempts','admission','maps','layouts')};compared=[]
 for mode in ('native','compiled'):
  cases,stages=check(mode,a.run/mode);compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages)])
  for name,data in (('cases',cases),('stages',stages)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=64,stage_rows=768,source_entries=480,failed_count_checks=0,successful_loads=64 if mode=='compiled' else 0))
  for label in POLICIES:
   cohort=[r for r in cases if r['policy']==label];steps=[r for r in stages if r['policy']==label];base={r['trial']:r for r in cases if r['policy']=='no_migration'}
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=sum(int(r['source_entries']) for r in cohort),parent_returns=16,continuations_completed=sum(int(r['continuation_completed']) for r in cohort),continuations_rejected=sum(r['phase']=='continuation' and r['returned']=='16' for r in steps),late_external_rejections=sum(r['phase'] in ('early_external','late_external') and r['returned']=='16' for r in steps),copies_rejected=sum(r['operation']=='4' and r['returned']=='16' for r in steps),reservations=sum(int(r['acquired']) for r in steps),releases=sum(int(r['released']) for r in steps),wrong_final_counters=sum(r['final_counter']!=base[r['trial']]['final_counter'] for r in cohort),changed_markers=sum(r['final_marker']!=r['initial_marker'] for r in cohort),errors=0))
 assert compared[0]==compared[1]
 first_cases,first_stages=check('native',a.first/'native',True)
 assert [{k:v for k,v in r.items() if k!='errors'} for r in first_cases]==[{k:v for k,v in r.items() if k!='errors'} for r in rows(a.run/'native/cases.csv.gz')]
 assert first_stages==rows(a.run/'native/stages.csv.gz')
 assert not (a.first/'compiled').exists()
 assert gzip.decompress((a.first/'component.o.gz').read_bytes())==gzip.decompress((a.run/'component.o.gz').read_bytes())
 output['attempts'].insert(0,dict(run=a.first.name,mode='native',controller_rc=10,trials=64,stage_rows=768,source_entries=480,failed_count_checks=48,successful_loads=0))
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
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==192 and len(layouts)==64*15
 records=dict(shared_state=('word0','word1','version'),continuation=('offset','delta','token','completed'),observations=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes'))
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,24,1),pending=(2,4,32,1),report=(2,4,64,1))
  assert len(selected)==3 and len({r['id'] for r in selected})==3 and all(int(r['id'])>0 for r in selected)
  for record,fields in records.items():
   members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
   assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
   assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
 output['maps']=[dict(run=a.run.name,**r) for r in maps]
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==15
 output['layouts']=[dict(run=a.run.name,programs=64,**dict(r)) for r in sorted(unique)]
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('128 final trials / 1536 stage rows match; per guest 16 released reservations reject continuations after closure, 16 transfers and 16 completion-before-close controls preserve both updates; 64 loads admit; first native count-check error retained.')
if __name__=='__main__':main()
