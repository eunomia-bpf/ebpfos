#!/usr/bin/env python3
"""Extract same-input results, timing distributions and complete admission."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,re,statistics
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
FORMS=['base','clean','fast','outline_control','outlined','reassoc','fast_reassoc']
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def write(name,rows):
 assert rows
 fields=list(rows[0]);[fields.append(k) for row in rows for k in row if k not in fields]
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows({k:format(v,'.6f') if isinstance(v,float) else v for k,v in r.items()} for r in rows)
 assert (HERE/name).stat().st_size<=1000000
def distribution(key,values,keys):
 v=sorted(values);return dict(zip(keys,key),windows=len(v),median_ns=statistics.median(v),p99_ns=v[math.ceil(.99*len(v))-1],minimum_ns=v[0],maximum_ns=v[-1])
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 selected=read(out/'selection.csv.gz');write('selection.csv',selected);names={x['function'] for x in selected};assert len(names)==2
 inventory={r['function']:r for r in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())};assert len(inventory)==135
 groups=collections.defaultdict(list);guests=[];loads=[];exports=[];bindings=[];checks=[];oracle=None;total_windows=total_calls=0;paths={}
 for arm,stage in [('native','native'),('base','compiled'),('clean','clean'),('fast','fast'),('outline_control','outline_control'),('outlined','outlined'),('reassoc','reassoc'),('fast_reassoc','fast_reassoc')]:
  candidates=sorted((out/'attempts').glob('*-'+stage));assert candidates,stage
  trial=candidates[-1];path=trial/trial.name;paths[arm]=path
  assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0'
  clocks=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clocks==['tsc','tsc']
  cmd=json.loads(gzip.decompress((trial/(trial.name+'-command.json.gz')).read_bytes()));guests.append(dict(arm=arm,label=trial.name,image_sha256=cmd['image_sha256'],clock_before=clocks[0],clock_after=clocks[1],vcpus=4,memory_mib=2048,actual_linux_entries_switched=0))
  bs=read(path/'bindings.csv.gz');assert len(bs)==3 and all(x['functions']=='2' for x in bs);khz={x['copy']:int(x['tsc_khz']) for x in bs};bindings.extend(dict(arm=arm,**x) for x in bs)
  rs=read(path/'samples.csv.gz');assert len(rs)==27072 and {x['function'] for x in rs}==names;values={};states={}
  for r in rs:
   key=r['function'],r['input'];assert r['byte_match']=='1';s=tuple(r['s'+str(i)] for i in range(8));assert key not in states or states[key]==s;states[key]=s
   if r['direct']=='1' and r['repetitions']=='1':
    value=int(r['result']);assert key not in values or values[key]==value;values[key]=value
  assert len(values)==48
  if oracle is None:oracle=values,states
  else:assert (values,states)==oracle
  for r in rs:
   n=int(r['repetitions']);assert int(r['result'])==values[r['function'],r['input']]*n&((1<<64)-1)
   groups[arm,'native_control' if r['direct']=='1' else 'bound',r['copy'],r['function'],r['input'],n].append(int(r['ticks'])*1e6/khz[r['copy']]/n)
  calls=sum(int(r['repetitions']) for r in rs);total_windows+=len(rs);total_calls+=calls;checks.append(dict(check=arm+'_complete_bytes_results_states',passed=1,count=len(rs),timed_source_calls=calls))
  if arm!='native':
   ads=read(path/'admissions.csv.gz');assert len(ads)==3 and all(r['result']=='0' and r['writer_rows']=='842' and int(r['verified'])<=1000000 for r in ads);loads.extend(dict(arm=arm,**r) for r in ads);exports.extend(dict(arm=arm,**r) for r in read(path/'exports.csv.gz'))
   for copy in range(3):
    log=gzip.decompress((path/('copy%d.verifier.gz'%copy)).read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log));assert set(inventory)<=safe
    if arm in ['outlined','outline_control']:assert '__px2_signed_product_compare' in safe
   assert all(r['bad_last_refused']=='1' for r in bs)
 assert len({r['image_sha256'] for r in guests})==1
 latency=[distribution(k,v,['arm','path','copy','function','input','repetitions']) for k,v in sorted(groups.items())];write('latency.csv',latency)
 lookup={(r['arm'],r['path'],r['copy'],r['function'],r['input'],r['repetitions']):r for r in latency};comparison=[]
 for name in sorted(names):
  for input in map(str,range(24)):
   for reps in [1,32]:
    ns=[lookup['native','bound',str(c),name,input,reps] for c in range(3)];nm=statistics.median(r['median_ns'] for r in ns)
    for form in FORMS:
     bs=[lookup[form,'bound',str(c),name,input,reps] for c in range(3)];cs=[lookup[form,'native_control',str(c),name,input,reps] for c in range(3)];bm=statistics.median(r['median_ns'] for r in bs)
     comparison.append(dict(form=form,function=name,input=input,repetitions=reps,native_median_ns=nm,compiled_median_ns=bm,excess_ns=bm-nm,native_p99_ns=statistics.median(r['p99_ns'] for r in ns),compiled_p99_ns=statistics.median(r['p99_ns'] for r in bs),compiled_copy_min_ns=min(r['median_ns'] for r in bs),compiled_copy_max_ns=max(r['median_ns'] for r in bs),within_guest_native_median_ns=statistics.median(r['median_ns'] for r in cs)))
 write('comparison.csv',comparison)
 paired=sorted((out/'attempts').glob('*-paired'))[-1];path=paired/paired.name;assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0';pr=read(path/'samples.csv.gz');ads=read(path/'admissions.csv.gz');assert len(ads)==12;pg=collections.defaultdict(list);pairs={}
 for r in pr:
  assert r['byte_match']=='1';n=int(r['repetitions']);assert int(r['result'])==oracle[0][r['function'],r['input']]*n&((1<<64)-1)
  pg[r['copy'],int(r['form']),r['function'],r['input'],n,int(r['direct'])].append(int(r['ticks'])*1e6/int(r['tsc_khz'])/n)
  key=r['copy'],r['function'],r['input'],n,r['trial'],r['direct'];pairs.setdefault(key,{})[int(r['form'])]=int(r['ticks'])*1e6/int(r['tsc_khz'])/n
 assert len(pr)==36096
 for r in ads:assert r['result']=='0' and r['writer_rows']=='842'
 for copy in range(3):
  for form in range(4):
   log=gzip.decompress((path/('%d-%d.verifier.gz'%(copy,form))).read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log));assert set(inventory)<=safe
   if form==3:assert '__px2_signed_product_compare' not in safe
 loads.extend(dict(arm=['base','fast','reassoc','fast_reassoc'][int(r['form'])]+'_paired',**r) for r in ads)
 write('paired-latency.csv',[distribution(k,v,['copy','form','function','input','repetitions','direct']) for k,v in sorted(pg.items())]);savings=collections.defaultdict(list)
 for key,forms in pairs.items():
  assert set(forms)=={0,1,2,3};copy,name,input,reps,trial,direct=key
  for form in [1,2,3]:savings[copy,name,input,reps,int(direct),form].append(forms[0]-forms[form])
 ps=[distribution(k,v,['copy','function','input','repetitions','direct','form']) for k,v in sorted(savings.items())];write('paired-savings.csv',ps)
 total_windows+=len(pr);total_calls+=sum(int(r['repetitions']) for r in pr)
 paired_command=json.loads(gzip.decompress((paired/(paired.name+'-command.json.gz')).read_bytes()));assert paired_command['image_sha256']==guests[0]['image_sha256'];assert [gzip.decompress((path/(n+'.gz')).read_bytes()).strip() for n in ['clock-before','clock-after']]==[b'tsc',b'tsc'];guests.append(dict(arm='paired',label=paired.name,image_sha256=paired_command['image_sha256'],clock_before='tsc',clock_after='tsc',vcpus=4,memory_mib=2048,actual_linux_entries_switched=0))
 context=sorted(out.glob('rt-context-*'))[-1];cp=context/'context';ca=read(cp/'admissions.csv.gz');assert len(ca)==3 and all(r['result']=='0' and r['writer_rows']=='842' for r in ca)
 for row in ca:
  text=gzip.decompress((cp/(row['form']+'.verifier.gz')).read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",text));assert set(inventory)<=safe
 rclock=[gzip.decompress((cp/(n+'.gz')).read_bytes()).strip() for n in ['clock-before','clock-after']];assert rclock==[b'tsc',b'tsc'];assert gzip.decompress((cp/'control.rc.gz').read_bytes()).strip()==b'0';command=json.loads(gzip.decompress((context/'context-command.json.gz').read_bytes()));guests.append(dict(arm='RT_native_context_admission_only',label=context.name,image_sha256=command['image_sha256'],clock_before='tsc',clock_after='tsc',vcpus=4,memory_mib=2048,actual_linux_entries_switched=0));write('rt-context-admissions.csv',ca)
 for name,rows in [('guests.csv',guests),('admissions.csv',loads),('exports.csv',exports),('bindings.csv',bindings),('checks.csv',checks),('inputs.csv',[dict(function=k[0],input=k[1],result=v,**{'s'+str(i):x for i,x in enumerate(oracle[1][k])}) for k,v in sorted(oracle[0].items())])]:write(name,rows)
 previous={r['function'] for r in csv.DictReader((HERE / '../sched-linked-state-cost/coverage.csv').open()) if r['either_body_timed']=='1'};union=previous|names
 latest=ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T150941Z/functions-01.csv';wk={r['function']:r for r in csv.DictReader(latest.open())}
 write('coverage.csv',[dict(function=n,in_retained_rt_object=1,body_timed_in_retained_object_studies=int(n in union),new_body_here=int(n not in previous and n in names),latest_wk_own_admitted=wk[n]['own_body_admitted'],latest_wk_closure_complete=wk[n]['closure_complete'],spill_bytes=r['spill_bytes'],inserted_null_checks=r['inserted_null_checks'],native_calls=r['native_boundary_calls'],loops=r['loops']) for n,r in inventory.items()])
 write('counts.csv',[dict(measure=k,value=v) for k,v in dict(retained_originals=135,latest_wk_admitted=sum(r['own_body_admitted']=='True' for r in wk.values()),objects_loaded=len(loads)+len(ca),timing_object_admissions=len(loads),RT_native_context_admissions=len(ca),KVM_guests=len(guests),same_input_windows=total_windows,timed_source_calls=total_calls,retained_body_coverage=len(union),retained_untimed=135-len(union),actual_linux_entries_switched_here=0,fixture_bindings_together=2,paired_windows=len(pr)).items()])
 print('Objects',len(loads),'windows',total_windows,'timed calls',total_calls,'retained coverage',len(union))
 for input in ['0','3','5','10','11','12','17','23']:
  rows=[r for r in comparison if r['function']=='vruntime_eligible' and r['input']==input and r['repetitions']==32];print(input,[(r['form'],round(r['compiled_median_ns'],3)) for r in rows])
if __name__=='__main__':main()
