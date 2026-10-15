#!/usr/bin/env python3
"""Extract complete-object admission, same-input timing and caller coverage."""
from pathlib import Path
import argparse,collections,csv,gzip,io,json,math,re,statistics
HERE=Path(__file__).resolve().parent
def write(name,rows):
 assert rows
 with (HERE/name).open('w') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows({k:format(v,'.6f') if isinstance(v,float) else v for k,v in row.items()} for row in rows)
def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--native',default='10-native');p.add_argument('--compiled',default='11-compiled');a=p.parse_args();out=a.out.resolve()
 inputs=json.loads(gzip.decompress((out/'borrowed-inputs.json.gz').read_bytes()));manifest=list(csv.DictReader((HERE/'inventory.csv').open()));selected=list(csv.DictReader((HERE/'selection.csv').open()));names={x['function'] for x in selected if x['status']=='selected'}
 arms={arm:out/'attempts'/label/label for arm,label in [('native',a.native),('compiled',a.compiled)]};checks=[];groups=collections.defaultdict(list);samples={};bindings=[];loads=[];exports=[];guests=[]
 for arm,path in arms.items():
  label=path.name;command=json.loads(gzip.decompress((path.parent/(label+'-command.json.gz')).read_bytes()));clock=[gzip.decompress((path/(n+'.gz')).read_bytes()).strip().decode() for n in ['clock-before','clock-after']];assert clock==['tsc','tsc'];assert gzip.decompress((path/'control.rc.gz').read_bytes()).strip()==b'0'
  guests.append(dict(arm=arm,label=label,image_sha256=command['image_sha256'],clock_before=clock[0],clock_after=clock[1],vcpus=4,memory_mib=2048,body_calls_under_busybox=0,actual_linux_entries_switched=0))
  bs=read(path/'bindings.csv.gz');assert len(bs)==3 and all(int(x['functions'])==63 for x in bs);khz={x['copy']:int(x['tsc_khz']) for x in bs}
  for row in bs:bindings.append(dict(arm=arm,**row,patch_ns=int(row['patch_ticks'])*1e6/khz[row['copy']]))
  rs=read(path/'samples.csv.gz');samples[arm]=rs;assert len(rs)==142128
  assert {x['function'] for x in rs}==names
  oracle={}
  for row in rs:
   key=(row['copy'],row['function'],row['input']);reps=int(row['repetitions']);value=int(row['result']);
   if row['direct']=='1' and reps==1:
    if key in oracle:assert oracle[key]==value
    oracle[key]=value
  assert len(oracle)==3*63*4
  for row in rs:
   key=(row['copy'],row['function'],row['input']);reps=int(row['repetitions']);assert int(row['result'])==(oracle[key]*reps)&((1<<64)-1)
   kind='bound' if row['direct']=='0' else 'original';groups[(arm,kind,row['copy'],row['function'],row['input'],reps)].append(int(row['ticks'])*1e6/khz[row['copy']]/reps)
  checks.append(dict(check=arm+'_same_input_windows',passed=1,count=len(rs),timed_source_calls=sum(int(x['repetitions']) for x in rs)))
  if arm=='compiled':
   ads=read(path/'admissions.csv.gz');assert len(ads)==3 and all(int(x['result'])==0 and int(x['writer_rows'])==842 and int(x['verified'])==15517 for x in ads);loads+=ads;exports=read(path/'exports.csv.gz')
   allnames={x['function'] for x in manifest}
   for copy in range(3):
    text=gzip.decompress((path/('copy%d.verifier.gz'%copy)).read_bytes()).decode();safe=set(re.findall(r"Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",text));assert allnames<=safe
   checks.append(dict(check='all_selected_originals_independently_checked_per_copy',passed=1,count=len(allnames),timed_source_calls=0));assert all(x['bad_last_refused']=='1' for x in bs)
  if arm=='native':native_oracle=oracle
  else:assert oracle==native_oracle
 assert guests[0]['image_sha256']==guests[1]['image_sha256']
 latency=[]
 for key,values in sorted(groups.items()):
  arm,kind,copy,name,input,reps=key;ordered=sorted(values)
  latency.append(dict(arm=arm,path=kind,copy=copy,function=name,input=input,repetitions=reps,windows=len(values),median_ns=statistics.median(values),p99_ns=ordered[math.ceil(.99*len(ordered))-1],minimum_ns=ordered[0],maximum_ns=ordered[-1]))
 write('latency.csv',latency);lookup={(x['arm'],x['path'],x['function'],x['input'],x['repetitions'],x['copy']):x for x in latency};comparison=[]
 for name in sorted(names):
  for input in map(str,range(4)):
   for reps in [1,32]:
    native=[lookup['native','bound',name,input,reps,str(c)] for c in range(3)];compiled=[lookup['compiled','bound',name,input,reps,str(c)] for c in range(3)];control=[lookup['compiled','original',name,input,reps,str(c)] for c in range(3)]
    nm=statistics.median(x['median_ns'] for x in native);bm=statistics.median(x['median_ns'] for x in compiled)
    comparison.append(dict(function=name,input=input,repetitions=reps,native_median_ns=nm,compiled_median_ns=bm,compiled_minus_native_ns=bm-nm,native_p99_ns=statistics.median(x['p99_ns'] for x in native),compiled_p99_ns=statistics.median(x['p99_ns'] for x in compiled),native_copy_median_min=min(x['median_ns'] for x in native),native_copy_median_max=max(x['median_ns'] for x in native),compiled_copy_median_min=min(x['median_ns'] for x in compiled),compiled_copy_median_max=max(x['median_ns'] for x in compiled),within_compiled_guest_native_median_ns=statistics.median(x['median_ns'] for x in control)))
 write('comparison.csv',comparison);write('bindings.csv',bindings);write('admissions.csv',loads);write('exports.csv',exports);write('guests.csv',guests);write('checks.csv',checks)
 coverage=[]
 for row in manifest:coverage.append(dict(function=row['function'],independently_checked=1,scalar_body_timed=int(row['function'] in names),real_linux_entry_switched=0,inserted_null_sites=row['inserted_null_checks'],llvm_spill_slots=row['spill_slots'],llvm_spill_bytes=row['spill_bytes'],internal_calls=int(row['nonintrinsic_calls'])-int(row['indirect_calls'])-int(row['declared_calls']),native_boundary_calls=row['native_boundary_calls'],lowered_instruction_or_helper_calls=row['indirect_calls'],natural_loops=row['loops'],iterator_calls=row['iterator_calls']))
 write('coverage.csv',coverage)
 counts=[dict(measure=k,value=v) for k,v in dict(selected_originals=len(manifest),independent_checks_per_copy=len(manifest),objects_loaded=3,writer_rows_per_object=842,source_globals_timed=len(names),actual_linux_entries_switched=0,fixture_bindings_together=63,native_timing_windows=len(samples['native']),compiled_timing_windows=len(samples['compiled']),total_timed_source_calls=sum(int(x['repetitions']) for rs in samples.values() for x in rs),untimed_originals=len(manifest)-len(names),spill_functions=sum(int(x['spill_slots'])>0 for x in manifest),spill_slots=sum(int(x['spill_slots']) for x in manifest),spill_bytes=sum(int(x['spill_bytes']) for x in manifest),inserted_null_sites=sum(int(x['inserted_null_checks']) for x in manifest),null_functions=sum(int(x['inserted_null_checks'])>0 for x in manifest),native_call_sites=sum(int(x['native_boundary_calls']) for x in manifest),native_call_functions=sum(int(x['native_boundary_calls'])>0 for x in manifest),loop_functions=sum(int(x['loops'])>0 for x in manifest)).items()];write('counts.csv',counts)
 print(json.dumps(counts));print('Largest 32-call excess medians:',sorted([x for x in comparison if x['repetitions']==32],key=lambda x:x['compiled_minus_native_ns'],reverse=True)[:6])
if __name__=='__main__':main()
