#!/usr/bin/env python3
"""Reconstruct parent and continuation access at each ordered publication boundary."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('early_publication','after_last_write','finish_before_close')
PHASES=('initialized','parent_held','finish_before_close','first_continuation','closed','early_copy','parent_returned','second_continuation','late_copy','following_read','following_write','final_read')
REPORT=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','running_claimed','cancel_won','count_release_previous','selected_offset')
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))
def equal(r,e):assert r=={k:str(v) for k,v in e.items()},(r,e)
def write(p,data):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--native-run',type=Path);p.add_argument('--incomplete-run',type=Path);a=p.parse_args()
 output={k:[] for k in ('cases','stages','reports','summary','attempts','admission','maps','layouts')};compared=[]
 for mode in ('native','compiled'):
  run=(a.native_run or a.run) if mode=='native' else a.run
  raw=run/mode;assert text(raw/'control.rc.gz').strip()=='0'
  assert rows(raw/'verdict.csv.gz')==[dict(failures='0',recursion_misses='0',source_entries='480')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==48 and len(stages)==576 and len(reports)==96
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);following,bias=delta+8,delta+13
    state=[initial,marker,0];pending=[0,0,0,0];hold=[0,0,0,0];parent_done=caller_done=0
    ops=(0,0,0,6,2,4,0,6,4,3,1,3)
    args=(0,0,0,0,0,0,0,0,0,bias,following,bias)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,arg,actual in zip(PHASES,ops,args,selected):
     obs=dict.fromkeys(REPORT,0)
     if phase=='parent_held':state[2]=4;pending=[0,delta+2,0 if policy==1 else 1,0];hold[0]=1
     if (phase=='finish_before_close' and policy==2) or (phase=='parent_returned' and policy!=2):
      state[0]+=delta;hold[1]=hold[2]=1;parent_done=caller_done=1
      if policy==1:pending[2]=1
     if op:
      obs.update(operation=op,execution_cpu=1)
      if op==6:
       obs['previous']=pending[2]
       if pending[2]!=1:obs.update(returned=125,deferred=1)
       else:
        obs.update(running_claimed=1,released=1,writes=1,count_release_previous=state[2],selected_offset=pending[0])
        index=pending[0]//8;state[index]+=pending[1];obs['returned']=state[index]
        pending[2]=4;pending[3]=1;state[2]-=4
      elif op==2:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==4:
       if state[2]!=1:obs.update(returned=16,deferred=1)
       else:state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==3:
       assert state[2]==2;obs['returned']=state[1]+arg
      elif op==1:
       assert state[2]==2;obs.update(previous=2,acquired=1,released=1,writes=1,count_release_previous=6,selected_offset=8)
       state[1]+=arg;obs['returned']=state[1]
     event={k:v for k,v in obs.items() if k!='operation'}
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),operation=op,arg=arg,flags=0,**event,word0=state[0],word1=state[1],version=state[2],offset=pending[0],delta=pending[1],continuation_phase=pending[2],completed=pending[3],reached=hold[0],release=hold[1],done=hold[2],timeouts=0,parent_done=parent_done,caller_done=caller_done))
    final=initial+delta+2+(0 if policy==0 else delta)+following
    parent_return=marker+delta if policy==0 else initial+delta
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,continuation_delta=delta+2,following_delta=following,bias=bias,parent_return=parent_return,first_continuation_return=125 if policy==1 else initial+delta+2+(delta if policy==2 else 0),second_continuation_return=initial+2*delta+2 if policy==1 else 125,final_counter=final,final_marker=marker+delta if policy==0 else marker,final_version=2,final_read=final+bias,source_entries=10,errors=0))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    parent=dict.fromkeys(REPORT,0);parent.update(operation=5,execution_cpu=2,returned=parent_return,previous=0,acquired=1,writes=1)
    reader=dict.fromkeys(REPORT,0);reader.update(operation=3,execution_cpu=1,returned=final+bias)
    for actor,report in enumerate((parent,reader)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=run.name,mode=mode,policy=label,trials=16,source_entries=160,held_parents=16,continuation_attempts=32,continuations_completed=16,continuations_rejected=16,migrations=16,reservations=32,releases=32,early_copy_successes=0 if policy==1 else 16,early_copy_rejections=16 if policy==1 else 0,changed_markers=16 if policy==0 else 0,missing_parent_updates=16 if policy==0 else 0,timeouts=0,unexpected_errors=0))
  reference={r['trial']:r for r in cases if r['policy']=='finish_before_close'}
  for r in cases:
   ref=reference[r['trial']]
   for field in ('final_counter','final_marker','final_read','parent_return'):assert (r[field]!=ref[field])==(r['policy']=='early_publication'),(r,field)
   assert r['final_version']==ref['final_version']
  compared.append([[{k:v for k,v in r.items() if k!='mode'} for r in data] for data in (cases,stages,reports)])
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=run.name,**r) for r in data)
  output['attempts'].append(dict(run=run.name,mode=mode,outcome='complete',controller_rc=0,trials=48,stage_rows=576,actor_reports=96,source_entries=480,successful_loads=48 if mode=='compiled' else 0,held_parents=48,continuations_completed=48,continuations_rejected=48,migrations=48,reservations=96,releases=96,early_copy_successes=32,early_copy_rejections=16,timeouts=0,recursion_misses=0,unexpected_errors=0))
 if a.incomplete_run:
  serial=gzip.decompress((a.incomplete_run/'compiled-serial.log.gz').read_bytes())
  assert b'PROTO_RESULTS_BEGIN' in serial and b'PROTO_RESULTS_END' not in serial and b'PROTO_COMPLETE' not in serial
  assert 'compiled guest incomplete' in text(a.incomplete_run/'failure.log.gz')
  failed={k:0 for k in output['attempts'][0]};failed.update(run=a.incomplete_run.name,mode='compiled',outcome='archive_incomplete',controller_rc='unknown')
  output['attempts'].insert(0,failed)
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
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==192 and len(layouts)==48*23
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
 output['layouts']=[dict(run=a.run.name,programs=48,**dict(r)) for r in sorted(unique)]
 for name,data in output.items():write(a.out/(name+'.csv'),data)
 print('96 trials / 1152 snapshots / 192 reports match; per guest 16 early publications release access before the parent last write and change the marker, 16 publications after the last write and 16 finish-first controls preserve results; all 48 loads admit.')
if __name__=='__main__':main()
