#!/usr/bin/env python3
"""Extract all timing windows, state checks and paired resident-object differences."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,re,statistics
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());FORMS=['base','clean','first','step']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 assert rows
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows({k:format(v,'.6f') if isinstance(v,float) else v for k,v in r.items()} for r in rows)
 assert (HERE/name).stat().st_size<=1000000,name
def stats(v):
 v=sorted(v);return dict(windows=len(v),median_ns=statistics.median(v),p99_ns=v[math.ceil(.99*len(v))-1],minimum_ns=v[0],maximum_ns=v[-1])
def latest(out,stage):
 p=sorted((out/'attempts').glob('*-'+stage))[-1];return p/p.name
def safe(p,inventory):
 log=gzip.decompress(p.read_bytes()).decode();found=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log));assert set(inventory)<=found
 return len(found)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();selection=read(out/'selection.csv.gz');names={r['function'] for r in selection};assert len(names)==3;write('selection.csv',selection)
 inventory={r['function']:r for r in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())};assert len(inventory)==135
 groups=collections.defaultdict(list);checks=[];bindings=[];exports=[];loads=[];guests=[];allrows={};states={};objects=0
 for arm in ['native','compiled','clean','first','step']:
  path=latest(out,arm);assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';command=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];guests.append(dict(arm=arm,label=path.name,image_sha256=command['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],real_linux_entries_switched=0))
  bs=read(path/'bindings.csv.gz');assert len(bs)==3 and all(int(r['functions'])==3 for r in bs);khz={r['copy']:int(r['tsc_khz']) for r in bs};bindings += [dict(arm=arm,**r,patch_ns=int(r['patch_ticks'])*1e6/khz[r['copy']]) for r in bs]
  rs=read(path/'samples.csv.gz');allrows[arm]=rs;assert len(rs)==27072 and {r['function'] for r in rs}==names;oracle={};logical={}
  for r in rs:
   key=r['function'],r['input'];state=tuple(r['s'+str(i)] for i in range(8));assert r['byte_match']=='1'
   if key in logical:assert logical[key]==state
   logical[key]=state
   if r['direct']=='1' and r['repetitions']=='1':
    if key in oracle:assert oracle[key]==int(r['result'])
    oracle[key]=int(r['result'])
  assert len(oracle)==48
  for r in rs:
   reps=int(r['repetitions']);assert int(r['result'])==(oracle[r['function'],r['input']]*reps)&((1<<64)-1);groups[arm,'original' if r['direct']=='1' else 'bound',r['copy'],r['function'],r['input'],reps].append(int(r['ticks'])*1e6/khz[r['copy']]/reps)
  states[arm]=oracle,logical;checks.append(dict(check=arm+'_same_input_complete_state_windows',passed=1,count=len(rs),timed_source_calls=sum(int(r['repetitions']) for r in rs)))
  if arm!='native':
   ls=read(path/'admissions.csv.gz');assert len(ls)==3 and all(r['result']=='0' and int(r['writer_rows'])==(841 if arm=='step' else 842) and 0<int(r['verified'])<=1000000 for r in ls);objects+=len(ls);loads += [dict(arm=arm,form='base' if arm=='compiled' else arm,**r) for r in ls];exports += [dict(arm=arm,**r) for r in read(path/'exports.csv.gz')]
   for copy in range(3):safe(path/('copy%d.verifier.gz'%copy),inventory)
   assert all(r['bad_last_refused']=='1' for r in bs)
 assert len({r['image_sha256'] for r in guests})==1;assert all(states['native']==s for s in states.values());checks.append(dict(check='separate_guest_return_sums_and_logical_states_identical',passed=1,count=48,timed_source_calls=0))
 write('inputs.csv',[dict(function=n,input=i,result=v,**{'s'+str(j):x for j,x in enumerate(states['native'][1][n,i])}) for (n,i),v in sorted(states['native'][0].items())])
 latency=[dict(arm=k[0],path=k[1],copy=k[2],function=k[3],input=k[4],repetitions=k[5],**stats(v)) for k,v in sorted(groups.items())];lookup={(r['arm'],r['path'],r['copy'],r['function'],r['input'],r['repetitions']):r for r in latency};comparison=[]
 for name in sorted(names):
  for input in map(str,range(16)):
   for reps in [1,32]:
    native=[lookup['native','bound',str(c),name,input,reps] for c in range(3)];nm=statistics.median(r['median_ns'] for r in native)
    for arm in ['compiled','clean','first','step']:
     compiled=[lookup[arm,'bound',str(c),name,input,reps] for c in range(3)];bm=statistics.median(r['median_ns'] for r in compiled)
     comparison.append(dict(form=arm,function=name,input=input,repetitions=reps,native_median_ns=nm,compiled_median_ns=bm,compiled_minus_native_ns=bm-nm,native_p99_ns=statistics.median(r['p99_ns'] for r in native),compiled_p99_ns=statistics.median(r['p99_ns'] for r in compiled),native_copy_median_min=min(r['median_ns'] for r in native),native_copy_median_max=max(r['median_ns'] for r in native),compiled_copy_median_min=min(r['median_ns'] for r in compiled),compiled_copy_median_max=max(r['median_ns'] for r in compiled),within_compiled_guest_native_median_ns=statistics.median(lookup[arm,'original',str(c),name,input,reps]['median_ns'] for c in range(3))))
 summary=[]
 for n in sorted(names):
  for form in ['compiled','clean','first','step']:
   rs=[r for r in comparison if r['function']==n and r['form']==form and r['repetitions']==32]
   summary.append(dict(function=n,form=form,native_median_ns=statistics.median(r['native_median_ns'] for r in rs),compiled_median_ns=statistics.median(r['compiled_median_ns'] for r in rs),native_input_median_min_ns=min(r['native_median_ns'] for r in rs),native_input_median_max_ns=max(r['native_median_ns'] for r in rs),compiled_input_median_min_ns=min(r['compiled_median_ns'] for r in rs),compiled_input_median_max_ns=max(r['compiled_median_ns'] for r in rs),native_input_p99_min_ns=min(r['native_p99_ns'] for r in rs),native_input_p99_max_ns=max(r['native_p99_ns'] for r in rs),compiled_input_p99_min_ns=min(r['compiled_p99_ns'] for r in rs),compiled_input_p99_max_ns=max(r['compiled_p99_ns'] for r in rs)))
 write('summary.csv',summary)
 failed=latest(out,'read');fr=read(failed/'admissions.csv.gz');assert len(fr)==1 and fr[0]['result']=='-13' and not read(failed/'samples.csv.gz');flog=gzip.decompress((failed/'copy0.verifier.gz').read_bytes()).decode();assert "invalid mem access 'scalar'" in flog
 failure_rows=[dict(context='timing',form='read',result=-13,processed=3850,reason="R3 invalid mem access 'scalar'",source_calls=0)]
 command=json.loads(gzip.decompress((failed.parent/(failed.name+'-command.json.gz')).read_bytes()));guests.append(dict(arm='refused_volatile_read_no_source_calls',label=failed.name,image_sha256=command['image_sha256'],clock_before='tsc',clock_after='tsc',real_linux_entries_switched=0))
 # Paired forms, alternated inside the same guest; native control on every window.
 path=latest(out,'paired');assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';prs=read(path/'samples.csv.gz');assert len(prs)==108288;pl=read(path/'admissions.csv.gz');assert len(pl)==12
 for r in pl:
  assert r['result']=='0' and int(r['writer_rows'])==(841 if r['form']=='3' else 842) and 0<int(r['verified'])<=1000000
  safe(path/(r['copy']+'-'+r['form']+'.verifier.gz'),inventory)
 loads += [dict(arm='paired',**r) for r in pl];objects+=12;pg=collections.defaultdict(list);pt={};diff=collections.defaultdict(list);incremental=collections.defaultdict(list);step_incremental=collections.defaultdict(list)
 for r in prs:
  assert r['byte_match']=='1';reps=int(r['repetitions']);assert int(r['result'])==(states['native'][0][r['function'],r['input']]*reps)&((1<<64)-1);key=r['copy'],r['function'],r['input'],reps,r['direct'];value=int(r['ticks'])*1e6/int(r['tsc_khz'])/reps;pg[key+(r['form'],)].append(value);pt[key+(r['trial'],r['form'])]=value
 for key,v in pt.items():
  if key[-1]=='1':
   incremental[key[:5]].append(v-pt[key[:-1]+('2',)]);step_incremental[key[:5]].append(v-pt[key[:-1]+('3',)])
  copy,name,input,reps,direct,trial,form=key
  if form=='0':
   for f in ['1','2','3']:diff[copy,name,input,reps,direct,f].append(v-pt[copy,name,input,reps,direct,trial,f])
 paired=[dict(copy=k[0],function=k[1],input=k[2],repetitions=k[3],direct=k[4],form=FORMS[int(k[5])],**stats(v)) for k,v in sorted(pg.items())];savings=[dict(copy=k[0],function=k[1],input=k[2],repetitions=k[3],direct=k[4],form=FORMS[int(k[5])],**stats(v)) for k,v in sorted(diff.items())];checks.append(dict(check='paired_alternating_forms_complete_state_windows',passed=1,count=len(prs),timed_source_calls=sum(int(r['repetitions']) for r in prs)))
 write('paired-incremental.csv',[dict(copy=k[0],function=k[1],input=k[2],repetitions=k[3],direct=k[4],**stats(v)) for k,v in sorted(incremental.items())])
 write('paired-step-incremental.csv',[dict(copy=k[0],function=k[1],input=k[2],repetitions=k[3],direct=k[4],**stats(v)) for k,v in sorted(step_incremental.items())])
 pair_summary=[]
 for n in sorted({x['function'] for x in paired}):
  for i in sorted({x['input'] for x in paired},key=int):
   for direct in ['0','1']:
    row=dict(function=n,input=i,direct=direct,repetitions=32)
    for form in FORMS:
     rs=[x for x in paired if x['function']==n and x['input']==i and x['direct']==direct and x['repetitions']==32 and x['form']==form];assert len(rs)==3
     row[form+'_median_ns']=statistics.median(x['median_ns'] for x in rs)
    for form in FORMS[1:]:
     rs=[x for x in savings if x['function']==n and x['input']==i and x['direct']==direct and x['repetitions']==32 and x['form']==form];assert len(rs)==3
     row['base_minus_'+form+'_paired_ns']=statistics.median(x['median_ns'] for x in rs)
    rs=[v for k,v in incremental.items() if k[1]==n and k[2]==i and k[3]==32 and k[4]==direct];assert len(rs)==3
    row['clean_minus_first_paired_ns']=statistics.median(statistics.median(v) for v in rs);rs=[v for k,v in step_incremental.items() if k[1]==n and k[2]==i and k[3]==32 and k[4]==direct];assert len(rs)==3;row['clean_minus_step_paired_ns']=statistics.median(statistics.median(v) for v in rs);pair_summary.append(row)
 write('paired-summary.csv',pair_summary)
 command=json.loads(gzip.decompress((path.parent/(path.name+'-command.json.gz')).read_bytes()));guests.append(dict(arm='paired',label=path.name,image_sha256=command['image_sha256'],clock_before='tsc',clock_after='tsc',real_linux_entries_switched=0));assert guests[-1]['image_sha256']==guests[0]['image_sha256']
 early=out/'attempts/12-step/12-step';log=gzip.decompress((early/'copy0.verifier.gz').read_bytes()).decode();assert 'processed 17056 insns (limit 1000000)' in log;safe(early/'copy0.verifier.gz',inventory);assert not read(early/'samples.csv.gz');objects+=1
 write('diagnostic-admissions.csv',[dict(context='early_step_fixture_gate',verifier_result=0,processed=17056,live_writer_rows=841,source_calls=0,reason='fixture required 842 live rows after unused generated step disappeared')])
 command=json.loads(gzip.decompress((early.parent/(early.name+'-command.json.gz')).read_bytes()));guests.append(dict(arm='admitted_but_fixture_row_count_gate_no_source_calls',label=early.name,image_sha256=command['image_sha256'],clock_before='tsc',clock_after='tsc',real_linux_entries_switched=0))
 # The transformed object also passes RT's actual non-sleepable entry context.
 contexts=sorted(out.glob('rt-context-*'));all_context=[]
 for context in contexts:
  cp=context/'context';ca=read(cp/'admissions.csv.gz');expected_rc=b'4' if ca[0]['result']!='0' else b'0';assert gzip.decompress((cp/'control.rc.gz').read_bytes()).strip()==expected_rc
  for row in ca:
   if row['result']=='0':
    assert int(row['writer_rows'])==(841 if row['form']=='step' else 842) and 0<int(row['verified'])<=1000000;safe(cp/(row['form']+'.verifier.gz'),inventory)
   else:
    assert row['result']=='-13' and row['form']=='read';log=gzip.decompress((cp/'read.verifier.gz').read_bytes()).decode();assert "invalid mem access 'scalar'" in log;failure_rows.append(dict(context='native_entry',form='read',result=-13,processed=3850,reason="R3 invalid mem access 'scalar'",source_calls=0))
  clocks=[gzip.decompress((cp/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc'];command=json.loads(gzip.decompress((context/'context-command.json.gz').read_bytes()));guests.append(dict(arm='RT_native_entry_context_admission_only',label=context.name,image_sha256=command['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],real_linux_entries_switched=0));all_context += [dict(context=context.name,**row) for row in ca];objects+=sum(x['result']=='0' for x in ca)
 assert len(all_context)==4;write('rt-context-admissions.csv',all_context);write('refusals.csv',failure_rows)
 # Keep RT's fixed scope separate from WK's latest completed table.
 wk=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T172810Z/functions-01.csv';latest_wk={r['function']:r for r in csv.DictReader(wk.open())};previous={r['function'] for r in csv.DictReader((HERE / '../sched-cpu-query-cost/coverage.csv').open()) if r['body_timed_in_retained_object_studies']=='1'};assert not names&previous;coverage=[]
 for name,r in inventory.items():coverage.append(dict(function=name,in_retained_rt_object=1,body_timed_in_retained_object_studies=int(name in names|previous),new_body_here=int(name in names),latest_wk_own_admitted=latest_wk[name]['own_body_admitted'],latest_wk_closure_complete=latest_wk[name]['closure_complete'],spill_bytes=r['spill_bytes'],inserted_null_checks=r['inserted_null_checks'],native_calls=r['native_boundary_calls'],loops=r['loops']))
 assert sum(latest_wk[n]['own_body_admitted']=='True' for n in names)==3
 counts=dict(rt_originals=135,latest_wk_originals=827,latest_wk_own_admitted=sum(r['own_body_admitted']=='True' for r in latest_wk.values()),new_bodies_timed=3,new_bodies_still_admitted_in_latest_WK=sum(latest_wk[n]['own_body_admitted']=='True' for n in names),retained_object_historical_union=len(names|previous),remaining_untimed=135-len(names|previous),full_objects_checked=objects,refused_objects=2,KVM_guests=len(guests),unchanged_writer_table_rows=842,baseline_live_writer_rows=842,step_live_writer_rows=841,separate_timing_windows=sum(len(rs) for rs in allrows.values()),paired_timing_windows=len(prs),timed_source_calls=sum(int(r['repetitions']) for rs in [*allrows.values(),prs] for r in rs),actual_linux_entries_switched=0,fixture_sites_bound_together=3)
 for name,rows in [('latency.csv',latency),('comparison.csv',comparison),('bindings.csv',bindings),('admissions.csv',loads),('exports.csv',exports),('guests.csv',guests),('checks.csv',checks),('coverage.csv',coverage),('paired-latency.csv',paired),('paired-savings.csv',savings),('counts.csv',[dict(measure=k,value=v) for k,v in counts.items()])]:write(name,rows)
 print(json.dumps(counts))
 for n in sorted(names):
  rs=[r for r in comparison if r['function']==n and r['form']=='compiled' and r['repetitions']==32];print(n,'native',statistics.median(r['native_median_ns'] for r in rs),'compiled',statistics.median(r['compiled_median_ns'] for r in rs),'excess',statistics.median(r['compiled_minus_native_ns'] for r in rs))
if __name__=='__main__':main()
