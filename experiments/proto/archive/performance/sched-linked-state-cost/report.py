#!/usr/bin/env python3
"""Extract timing and complete-state comparisons, preserving all tails."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,re,statistics
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 assert rows
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows({k:format(v,'.6f') if isinstance(v,float) else v for k,v in r.items()} for r in rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--native',default='02-native');p.add_argument('--compiled',default='03-compiled');a=p.parse_args();out=a.out.resolve()
 selection=read(out/'selection.csv.gz');names={r['function'] for r in selection};assert len(names)==10;write('selection.csv',selection)
 inventory={r['function']:r for r in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())};assert len(inventory)==135
 groups=collections.defaultdict(list);checks=[];bindings=[];exports=[];loads=[];guests=[];allrows={};inputs=[];state_by_arm={}
 for arm,label in [('native',a.native),('compiled',a.compiled)]:
  path=out/'attempts'/label/label;assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';command=json.loads(gzip.decompress((path.parent/(label+'-command.json.gz')).read_bytes()));clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];guests.append(dict(arm=arm,label=label,image_sha256=command['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],vcpus=4,memory_mib=2048,real_linux_entries_switched=0))
  bs=read(path/'bindings.csv.gz');assert len(bs)==3 and all(int(r['functions'])==10 for r in bs);khz={r['copy']:int(r['tsc_khz']) for r in bs};bindings += [dict(arm=arm,**r,patch_ns=int(r['patch_ticks'])*1e6/khz[r['copy']]) for r in bs]
  rs=read(path/'samples.csv.gz');allrows[arm]=rs;assert len(rs)==22560 and {r['function'] for r in rs}==names;oracle={};states={}
  for r in rs:
   key=(r['function'],r['input']);state=tuple(r['s'+str(i)] for i in range(8));assert r['byte_match']=='1'
   if key in states:assert states[key]==state
   states[key]=state
   if r['direct']=='1' and r['repetitions']=='1':
    if key in oracle:assert oracle[key]==int(r['result'])
    oracle[key]=int(r['result'])
  assert len(oracle)==40
  for r in rs:
   reps=int(r['repetitions']);assert int(r['result'])==(oracle[r['function'],r['input']]*reps)&((1<<64)-1);groups[arm,'original' if r['direct']=='1' else 'bound',r['copy'],r['function'],r['input'],reps].append(int(r['ticks'])*1e6/khz[r['copy']]/reps)
  state_by_arm[arm]=(oracle,states);checks.append(dict(check=arm+'_same_input_complete_state_windows',passed=1,count=len(rs),timed_source_calls=sum(int(r['repetitions']) for r in rs)))
  if arm=='compiled':
   loads=read(path/'admissions.csv.gz');exports=read(path/'exports.csv.gz');assert len(loads)==3 and all(r['result']=='0' and r['writer_rows']=='842' and r['verified']=='15517' for r in loads)
   for copy in range(3):
    log=gzip.decompress((path/('copy%d.verifier.gz'%copy)).read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log));assert set(inventory)<=safe
   assert all(r['bad_last_refused']=='1' for r in bs);checks.append(dict(check='all135_originals_independently_checked_each_copy',passed=1,count=135,timed_source_calls=0))
 assert guests[0]['image_sha256']==guests[1]['image_sha256'];assert state_by_arm['native']==state_by_arm['compiled'];checks.append(dict(check='separate_guest_results_and_logical_states_identical',passed=1,count=40,timed_source_calls=0))
 for key,value in sorted(state_by_arm['native'][0].items()):
  name,input=key;inputs.append(dict(function=name,input=input,result=value,**{'s'+str(i):x for i,x in enumerate(state_by_arm['native'][1][key])}))
 latency=[]
 for key,values in sorted(groups.items()):
  arm,path,copy,name,input,reps=key;v=sorted(values);latency.append(dict(arm=arm,path=path,copy=copy,function=name,input=input,repetitions=reps,windows=len(v),median_ns=statistics.median(v),p99_ns=v[math.ceil(.99*len(v))-1],minimum_ns=v[0],maximum_ns=v[-1]))
 lookup={(r['arm'],r['path'],r['copy'],r['function'],r['input'],r['repetitions']):r for r in latency};comparison=[]
 for name in sorted(names):
  for input in map(str,range(4)):
   for reps in [1,32]:
    native=[lookup['native','bound',str(c),name,input,reps] for c in range(3)];compiled=[lookup['compiled','bound',str(c),name,input,reps] for c in range(3)];control=[lookup['compiled','original',str(c),name,input,reps] for c in range(3)];nm=statistics.median(r['median_ns'] for r in native);bm=statistics.median(r['median_ns'] for r in compiled)
    comparison.append(dict(function=name,input=input,repetitions=reps,native_median_ns=nm,compiled_median_ns=bm,compiled_minus_native_ns=bm-nm,native_p99_ns=statistics.median(r['p99_ns'] for r in native),compiled_p99_ns=statistics.median(r['p99_ns'] for r in compiled),native_copy_median_min=min(r['median_ns'] for r in native),native_copy_median_max=max(r['median_ns'] for r in native),compiled_copy_median_min=min(r['median_ns'] for r in compiled),compiled_copy_median_max=max(r['median_ns'] for r in compiled),within_compiled_guest_native_median_ns=statistics.median(r['median_ns'] for r in control)))
 # Preserve the latest source-table scope separately from RT's fixed object.
 wk=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T142559Z/functions-01.csv';latest={r['function']:r for r in csv.DictReader(wk.open())};coverage=[];previous={r['function'] for r in csv.DictReader((HERE / '../sched-linked-body-cost/selection.csv').open()) if r['status']=='selected'}
 for name,r in inventory.items():
  coverage.append(dict(function=name,in_rt_linked_object=1,current_body_timed=int(name in names),previous_scalar_body_timed=int(name in previous),either_body_timed=int(name in names|previous),latest_wk_own_admitted=latest[name]['own_body_admitted'],latest_wk_closure_complete=latest[name]['closure_complete'],real_entry_switched=0,inserted_null_checks=r['inserted_null_checks'],spill_slots=r['spill_slots'],native_boundary_calls=r['native_boundary_calls'],loops=r['loops']))
 counts=dict(rt_originals=135,latest_wk_originals=827,latest_wk_own_admitted=sum(r['own_body_admitted']=='True' for r in latest.values()),new_bodies_timed=10,independent_checks_per_copy=135,objects_loaded=3,writer_rows_per_object=842,native_timing_windows=22560,compiled_timing_windows=22560,timed_source_calls=sum(int(r['repetitions']) for rs in allrows.values() for r in rs),recorded_logical_state_words=sum(len(rs)*8 for rs in allrows.values()),new_body_historical_union=len(names|previous),rt_untimed_after_union=135-len(names|previous),actual_linux_entries_switched=0,fixture_sites_bound_together=10)
 for name,rows in [('inputs.csv',inputs),('latency.csv',latency),('comparison.csv',comparison),('bindings.csv',bindings),('admissions.csv',loads),('exports.csv',exports),('guests.csv',guests),('checks.csv',checks),('coverage.csv',coverage),('counts.csv',[dict(measure=k,value=v) for k,v in counts.items()])]:write(name,rows)
 print(json.dumps(counts));print('32-call medians:')
 for r in comparison:
  if r['repetitions']==32:print(r['function'],r['input'],round(r['native_median_ns'],3),round(r['compiled_median_ns'],3),round(r['compiled_minus_native_ns'],3))
if __name__=='__main__':main()
