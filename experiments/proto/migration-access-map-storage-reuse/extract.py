#!/usr/bin/env python3
"""Measure retained HASH-record contents across two same-CPU replacements."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
POLICIES=('preallocated_late_read','allocated_late_read','preallocated_saved_fields')
PHASES=('initialized','parent_returned','closed','initial_copy','old_claimed','first_published','first_completed','between_replacements_copy','second_published','held_copy','old_returned','between_copy','last_completed','final_copy','final_read')
REPORT=('operation','execution_cpu','returned','previous','acquired','released','deferred','writes','remaining_previous','selected_offset','observed_delta','count_release_previous','enrolled','enrollment_previous','active_observed','published','publication_attempted','cleanup_previous','cleanup_remaining','publication_key','map_status')
def text(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(text(p))))
def equal(r,e):assert r=={k:str(v) for k,v in e.items()},(r,e)
def write(p,data):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert p.stat().st_size<=1000000

def collect(a,initial_attempt):
 output={k:[] for k in ('cases','stages','reports','summary','attempts','differential','admission','maps','layouts')};compared=[]
 for mode in ('native','compiled'):
  raw=a.run/mode;controller_failed=initial_attempt and mode=='compiled';assert text(raw/'control.rc.gz').strip()==('10' if controller_failed else '0')
  assert rows(raw/'verdict.csv.gz')==[dict(failures='16' if controller_failed else '0',recursion_misses='0',source_entries='672')]
  cases,stages,reports=[rows(raw/(name+'.csv.gz')) for name in ('cases','stages','reports')]
  assert len(cases)==48 and len(stages)==720 and len(reports)==96
  for policy,label in enumerate(POLICIES):
   cohort=[r for r in cases if r['policy']==label];assert len(cohort)==16
   reused=mode=='compiled' and policy!=2
   for trial,row in enumerate(cohort):
    initial,marker=100+13*trial,1000+17*trial;delta=1+2*(trial%4);bias=delta+13
    state=[initial,marker,0,0,0];pending=[[0,0,0] for _ in range(2)];present=[0,0];hold=[0,0,0,0];caller_done=0
    ops=(0,1,3,4,0,6,2,4,6,4,0,4,2,4,5)
    selected=[r for r in stages if (r['policy'],int(r['trial']))==(label,trial)];assert [r['phase'] for r in selected]==list(PHASES)
    for phase,op,actual in zip(PHASES,ops,selected):
     key=arg=flags=0
     if op==1:arg=delta
     if op==5:arg=bias
     obs=dict.fromkeys(REPORT,0)
     if phase=='old_claimed':pending[0][2]=0;hold[0]=1
     if phase=='old_returned':state[0]+=delta+(6 if reused else 2);state[3]-=1;hold[1]=hold[2]=caller_done=1
     if op:
      obs.update(operation=op,execution_cpu=1)
      if op==1:
       state[0]+=arg;state[2:]=[4,1,1];pending[0]=[0,arg+2,1];present[0]=1
       obs.update(acquired=1,writes=1,published=1,publication_attempted=1,returned=state[0])
      elif op==3:obs['previous']=obs['returned']=state[2];state[2]|=1
      elif op==4:
       if state[2]!=1:obs.update(returned=16,deferred=1)
       else:state[0],state[1]=state[1],state[0];state[2]=2;obs.update(previous=1,returned=1)
      elif op==6:
       obs.update(previous=state[3],enrollment_previous=state[3],enrolled=1,active_observed=1,publication_attempted=1,published=1)
       state[3]+=1;pending[0]=[0,pending[0][1]+2,1];obs['returned']=state[3]
      elif op==2:
       c=pending[key];assert present[key] and c[2]==1;c[2]=0;state[0]+=c[1]
       obs.update(previous=1,returned=state[0],writes=1,selected_offset=c[0],observed_delta=c[1],remaining_previous=state[3]);state[3]-=1
       if obs['remaining_previous']==1 and state[4]:obs.update(released=1,count_release_previous=state[2]);state[2]-=4;state[4]=0
      elif op==5:assert state[2]==2;obs['returned']=state[1]+arg
     records={}
     for i in range(2):records.update({f'record{i}_present':present[i],f'offset{i}':pending[i][0],f'delta{i}':pending[i][1],f'active{i}':pending[i][2]})
     equal(actual,dict(mode=mode,policy=label,trial=trial,phase=phase,executed=int(bool(op)),key=key,arg=arg,flags=flags,**obs,word0=state[0],word1=state[1],version=state[2],remaining=state[3],reservation_active=state[4],**records,reached=hold[0],release=hold[1],done=hold[2],timeouts=0,caller_done=caller_done))
    observed=delta+(6 if reused else 2);old_value=initial+2*delta+4+observed;counter=initial+4*delta+12+(4 if reused else 0)
    equal(row,dict(mode=mode,policy=label,trial=trial,initial_counter=initial,initial_marker=marker,parent_delta=delta,old_delta=delta+2,first_delta=delta+4,last_delta=delta+6,bias=bias,parent_return=initial+delta,first_publish_return=2,first_return=initial+2*delta+4,second_publish_return=2,old_observed_delta=observed,old_return=old_value,old_remaining_previous=2,between_copy=16,last_return=counter,last_remaining_previous=1,last_released=1,final_copy=1,final_counter=counter,final_marker=marker,final_version=2,final_remaining=0,final_active=0,final_read=counter+bias,reservations=1,releases=1,source_entries=14,errors=int(controller_failed and policy==1)))
    selected_reports=[r for r in reports if (r['policy'],int(r['trial']))==(label,trial)];assert [r['actor'] for r in selected_reports]==['0','1']
    old=dict.fromkeys(REPORT,0);old.update(operation=2,execution_cpu=2,returned=old_value,previous=1,writes=1,remaining_previous=2,observed_delta=observed)
    release=dict.fromkeys(REPORT,0);release.update(operation=7,execution_cpu=1,returned=1)
    for actor,report in enumerate((old,release)):equal(selected_reports[actor],dict(mode=mode,policy=label,trial=trial,actor=actor,**report))
   output['summary'].append(dict(run=a.run.name,mode=mode,policy=label,trials=16,source_entries=224,count_reservations=32,successful_publications=48,running_record_replacements=32,continuations_completed=48,reservations=16,releases=16,migrations=16,copies_refused=64,changed_old_delta=16 if reused else 0,wrong_counter_sums=16 if reused else 0,count_underflows=0,changed_markers=0,timeouts=0,controller_expectation_failures=16 if controller_failed and policy==1 else 0,unexpected_errors=0))
  for row in cases:
   expected=int(row['initial_counter'])+sum(int(row[k]) for k in ('parent_delta','old_delta','first_delta','last_delta'))
   changed=mode=='compiled' and row['policy']!=POLICIES[2]
   assert int(row['final_counter'])-expected==(4 if changed else 0)
   assert row['final_marker']==row['initial_marker']
  compared.append((cases,stages,reports))
  for name,data in (('cases',cases),('stages',stages),('reports',reports)):output[name].extend(dict(run=a.run.name,**r) for r in data)
  output['attempts'].append(dict(run=a.run.name,mode=mode,controller_rc=10 if controller_failed else 0,trials=48,stage_rows=720,actor_reports=96,source_entries=672,successful_loads=48 if mode=='compiled' else 0,count_reservations=96,successful_publications=144,running_record_replacements=96,continuations_completed=144,reservations=48,releases=48,migrations=48,copy_attempts=240,copies_refused=192,changed_old_delta=32 if mode=='compiled' else 0,wrong_counter_sums=32 if mode=='compiled' else 0,count_underflows=0,changed_markers=0,timeouts=0,recursion_misses=0,controller_expectation_failures=16 if controller_failed else 0,unexpected_errors=0))
 # Preserve observed differences; independently check their cells against the
 # concrete schedule, rather than declaring unlike storage models equivalent.
 def check_difference(n,j,fields):
  diff={k for k in n if k!='mode' and n[k]!=j[k]};assert diff==set(fields),(diff,fields,n,j)
  for k in fields:assert int(j[k])-int(n[k])==(1 if k=='errors' else 4),(k,n,j)
 native,jit=compared
 phase_fields=dict(old_returned=('word0',),between_copy=('word0',),last_completed=('word0','returned'),final_copy=('word1',),final_read=('word1','returned'))
 for n,j in zip(native[0],jit[0]):
  changed=n['policy']!=POLICIES[2]
  check_difference(n,j,(('old_observed_delta','old_return','last_return','final_counter','final_read')+ (('errors',) if initial_attempt and n['policy']==POLICIES[1] else ())) if changed else ())
  output['differential'].append(dict(run=a.run.name,policy=n['policy'],trial=n['trial'],native_old_delta=n['old_observed_delta'],jit_old_delta=j['old_observed_delta'],native_counter=n['final_counter'],jit_counter=j['final_counter'],counter_difference=int(j['final_counter'])-int(n['final_counter']),same_results=int(not changed)))
 for n,j in zip(native[1],jit[1]):check_difference(n,j,phase_fields.get(n['phase'],()) if n['policy']!=POLICIES[2] else ())
 for n,j in zip(native[2],jit[2]):check_difference(n,j,('observed_delta','returned') if n['policy']!=POLICIES[2] and n['actor']=='0' else ())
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
 maps,layouts=rows(raw/'maps.csv.gz'),rows(raw/'layouts.csv.gz');assert len(maps)==192 and len(layouts)==48*33
 records=dict(shared_state=('word0','word1','version','remaining','reservation_active'),continuation=('offset','delta','active'),hold_control=('reached','release','done','timeouts'),observations=REPORT)
 for program in {r['program'] for r in maps}:
  selected=[r for r in maps if r['program']==program]
  assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected}==dict(state=(2,4,40,1),pending=(1,4,24,2),report=(2,4,168,2),hold=(2,4,32,1))
  policy=int(program.split('-')[1]);assert all(int(r['map_flags'])==(int(policy==1) if r['map']=='pending' else 0) for r in selected)
  assert len(selected)==4 and len({r['id'] for r in selected})==4 and all(int(r['id'])>0 for r in selected)
  for record,fields in records.items():
   members=[r for r in layouts if r['program']==program and r['record']==record];assert len(members)==len(fields)
   assert {r['member']:int(r['offset']) for r in members}=={f:8*i for i,f in enumerate(fields)}
   assert all(int(r['record_bytes'])==8*len(fields) and r['member_bytes']=='8' for r in members)
 output['maps'].extend(dict(run=a.run.name,mode='compiled',**r) for r in maps)
 native_maps=rows(a.run/'native'/'maps.csv.gz');assert len(native_maps)==48
 for r in native_maps:
  assert int(r['map_flags'])==int(r['program'].split('-')[1]=='1')
  assert r['map']=='pending' and tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries'))==(1,4,24,2) and int(r['id'])>0
 output['maps'].extend(dict(run=a.run.name,mode='native',**r) for r in native_maps)
 unique={tuple((k,v) for k,v in r.items() if k!='program') for r in layouts};assert len(unique)==33
 output['layouts'].extend(dict(run=a.run.name,programs=48,**dict(r)) for r in sorted(unique))
 return output

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);parser.add_argument('--first-run',type=Path);parser.add_argument('--out',type=Path,default=HERE);a=parser.parse_args()
 combined={}
 runs=((a.first_run,True),(a.run,False)) if a.first_run else ((a.run,False),)
 for run,initial in runs:
  for name,data in collect(argparse.Namespace(run=run),initial).items():combined.setdefault(name,[]).extend(data)
 for name,data in combined.items():write(a.out/(name+'.csv'),data)
 print(f'{len(runs)} attempts: {len(combined["cases"])} execution cases / {len(combined["stages"])} snapshots / {len(combined["reports"])} reports; {len(combined["admission"])} stock admissions. Each attempt has 32 unlike late-read native/JIT pairs, 16 matching saved-field pairs. Initial rc10/16 expectation failures retained when --first-run is supplied; corrected guests pass.')
if __name__=='__main__':main()
