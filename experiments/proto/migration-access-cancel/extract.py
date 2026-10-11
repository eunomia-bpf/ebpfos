#!/usr/bin/env python3
"""Reconstruct cancellation/access ownership and compare separate native/JIT guests."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('no_cancel','cancel_without_running_claim','claim_running','cancel_before_start')
PHASES=('initialized','parent_returned','continuation_held','closed','cancelled','late_write','early_copy','continuation_returned','copy_finished','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','running_claimed','cancel_won','count_release_previous','selected_offset')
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
  raw=a.run/mode
  assert text(raw/'control.rc.gz').strip()=='0'
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='576')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==64 and len(stages)==768 and len(reports)==128
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);following,bias=delta+4,delta+13
    state=[initial,marker,0];pending=[0,0,0,0];hold=[0,0,0,0];parent_done=caller_done=0
    ops=(0,5,0,2 if policy else 0,7 if policy else 0,1 if policy else 0,4 if policy else 0,0,4 if policy==2 else 0,3,1,3)
    args=(0,delta,0,0,0,99,0,0,0,bias,following,bias)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)]
    assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,arg,actual in zip(PHASES,ops,args,selected):
     previous=acquired=released=deferred=writes=returned=running_claimed=cancel_won=count_release_previous=selected_offset=0
     if phase=='continuation_held' and policy!=3:
      pending[2]=1 if policy==1 else 2;hold[0]=1
     if phase=='continuation_returned':
      caller_done=1
      if policy!=3:
       state[0]+=delta+2;hold[1]=hold[2]=1
       if policy!=1:state[2]-=4;pending[2]=4;pending[3]=1
     if op==5:
      previous=state[2];acquired=1;state[2]+=4;state[0]+=arg;returned=state[0];writes=1
      pending=[0,arg+2,1,0];parent_done=1
     elif op==2:previous=state[2];returned=previous;state[2]|=1
     elif op==7:
      previous=pending[2]
      if previous!=1:deferred=1;returned=16
      else:
       pending[2]=3;cancel_won=released=1;count_release_previous=state[2];state[2]-=4;returned=1
     elif op==4:
      if state[2]!=1:deferred=1;returned=16
      else:state[0],state[1]=state[1],state[0];state[2]=2;previous=returned=1
     elif op==3:
      assert state[2] in (0,2);returned=state[int(state[2]==2)]+arg
     elif op==1:
      if state[2]&3 not in (0,2):deferred=1;returned=16
      else:
       tag=state[2]&3;previous=state[2];acquired=1;state[2]+=4
       index=int(tag==2);selected_offset=8*index;state[index]+=arg;returned=state[index];writes=1
       count_release_previous=state[2];state[2]-=4;released=1
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),operation=op,arg=arg,execution_cpu=int(bool(op)),returned=returned,previous=previous,acquired=acquired,released=released,deferred=deferred,writes=writes,running_claimed=running_claimed,cancel_won=cancel_won,count_release_previous=count_release_previous,selected_offset=selected_offset,word0=state[0],word1=state[1],version=state[2],offset=pending[0],delta=pending[1],continuation_phase=pending[2],completed=pending[3],reached=hold[0],release=hold[1],done=hold[2],timeouts=0,parent_done=parent_done,caller_done=caller_done))
    final=initial+delta+(delta+2 if policy in (0,2) else 0)+following
    child_return=marker+delta+2 if policy==1 else 125 if policy==3 else initial+2*delta+2
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,delta=delta,continuation_delta=delta+2,following_delta=following,bias=bias,parent_return=initial+delta,continuation_return=child_return,continuation_completed=int(policy in (0,2)),final_counter=final,final_marker=marker+delta+2 if policy==1 else marker,final_version=2 if policy else 0,final_read=final+bias,source_entries=(6,10,11,9)[policy],errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    child=dict.fromkeys(REPORT,0);child.update(operation=6,execution_cpu=2,returned=child_return,previous=3 if policy==3 else 1,released=int(policy in (0,2)),deferred=int(policy==3),writes=int(policy!=3),running_claimed=int(policy in (0,2)),count_release_previous=4 if policy==0 else 5 if policy==2 else 0)
    reader=dict.fromkeys(REPORT,0);reader.update(operation=3,execution_cpu=1,returned=final+bias)
    for actor,report in enumerate((child,reader)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   steps=[r for r in stages if r['policy']==label]
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=16*(6,10,11,9)[policy],parent_returns=16,held_continuations=0 if policy==3 else 16,continuations_writing=0 if policy==3 else 16,continuations_rejected=16 if policy==3 else 0,cancellation_attempts=16 if policy else 0,cancellations_won=16 if policy in (1,3) else 0,cancellations_rejected=16 if policy==2 else 0,late_writer_rejections=16 if policy else 0,copies_rejected=16 if policy==2 else 0,reservations=32,releases=32,wrong_continuation_returns=16 if policy==1 else 0,changed_markers=16 if policy==1 else 0,unexpected_errors=0,timeouts=0))
  baseline={r['trial']:r for r in cases if r['policy']=='no_cancel'}
  for r in cases:
   ref=baseline[r['trial']]
   for field in ('final_counter','final_read'):assert (r[field]!=ref[field])==(r['policy'] in ('cancel_without_running_claim','cancel_before_start'))
   assert (r['final_marker']!=ref['final_marker'])==(r['policy']=='cancel_without_running_claim')
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)])
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=0,trials=64,stage_rows=768,actor_reports=128,source_entries=576,successful_loads=64 if mode=='compiled' else 0,held_continuations=48,continuations_rejected=16,cancellations_won=32,cancellations_rejected=16,late_writers_rejected=48,early_copies_rejected=16,reservations=128,releases=128,timeouts=0,recursion_misses=0,unexpected_errors=0))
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
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==256 and len(layouts)==64*23
 records=dict(shared_state=('word0','word1','version'),continuation=('offset','delta','phase','completed'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,24,1),pending=(2,4,32,1),hold=(2,4,32,1),report=(2,4,96,2))
  assert len(selected)==4 and len({r['id'] for r in selected})==4 and all(int(r['id'])>0 for r in selected)
  for record,fields in records.items():
   members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
   assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
   assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
 output['maps']=[dict(run=a.run.name,**r) for r in maps]
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==23
 output['layouts']=[dict(run=a.run.name,programs=64,**dict(r)) for r in sorted(unique)]
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('128 trials / 1536 snapshots / 256 reports match; per guest 16 cancellations of started-but-pending continuations permit wrong-field updates, 16 running claims reject cancellation and 16 pre-start cancellations suppress updates; 64 loads admit.')
if __name__=='__main__':main()
