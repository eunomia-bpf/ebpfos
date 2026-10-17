#!/usr/bin/env python3
"""Retain whole-object refusals and timing only for the executed linked subset."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,collections,statistics
HERE=Path(__file__).resolve().parent
def table(p):
 with gzip.open(p,'rt') as f:yield from csv.DictReader(f)
def q(values,p):
 a=sorted(values);x=(len(a)-1)*p;i=int(x);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
def write(name,rows):
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000,name
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--native',default='05-native');p.add_argument('--compiled',default='09-compiled');p.add_argument('--whole',default='11-load');p.add_argument('--whole-build',default='10-build');a=p.parse_args();expected={};groups=collections.defaultdict(list);pairs=collections.defaultdict(dict);admissions=[];binding=[];status=[];switches=[];checks=[];windows=collections.Counter()
 for r in table(a.raw/a.native/'samples.csv.gz'):
  if r['direct_native']=='1' and r['repetitions']=='1':
   key=(r['id'],r['cohort']);value=int(r['result']);assert key not in expected or expected[key]==value;expected[key]=value
 for arm,label in [('native',a.native),('compiled',a.compiled)]:
  d=a.raw/label
  for n in ['module','control','unload']:assert gzip.decompress((d/(n+'.rc.gz')).read_bytes()).strip()==b'0'
  for n in ['clock-before','clock-after']:assert gzip.decompress((d/(n+'.gz')).read_bytes()).strip()==b'tsc'
  s=next(table(d/'status.csv.gz'));assert s['bad']==s['mixed']==s['late']=='0';khz=int(s['tsc_khz']);status.append(dict(arm=arm,epoch=s['epoch'],worker_source_calls=s['calls'],result_mismatches=s['bad'],mixed_enclosing_generations=s['mixed'],patch_target_mismatches=s['late'],tsc_khz=khz,clock_before='tsc',clock_after='tsc'))
  for r in table(d/'publications.csv.gz'):assert r['parked']=='4';switches.append(dict(arm=arm,**r,boundary_ms=int(r['boundary_ticks'])/khz,patch_ms=int(r['patch_ticks'])/khz,source_bindings=63,marker_bindings=1,common_quiescent_boundaries=1))
  count=0
  for r in table(d/'checks.csv.gz'):assert r['pass']=='1',r;count+=1
  checks.append(dict(arm=arm,passing_checks=count))
  for r in table(d/'admission.csv.gz'):
   assert r['result']=='0' and r['functions']=='65'
   log=gzip.decompress((d/('set'+r['generation']+'-verifier.log.gz')).read_bytes()).decode();assert len(re.findall(r'^Validating ',log,re.M))==64
   admissions.append(dict(arm=arm,**r,independent_global_checks=64))
  for r in table(d/'bindings.csv.gz'):binding.append(dict(arm=arm,**r))
  for r in table(d/'samples.csv.gz'):
   reps=int(r['repetitions']);key=(r['id'],r['cohort']);assert int(r['result'])==(expected[key]*reps)&((1<<64)-1)
   ticks=int(r['tsc_ticks'])/reps;group=(arm,r['phase'],r['id'],r['function'],r['cohort'],r['direct_native'],r['repetitions']);groups[group].append(ticks);windows[arm]+=1
   if reps==1024:pairs[(arm,r['phase'],r['id'],r['function'],r['cohort'],r['trial'])][r['direct_native']]=ticks
 latency=[]
 for key,values in sorted(groups.items()):
  arm,phase,uid,name,cohort,mode,reps=key;khz=next(s['tsc_khz'] for s in status if s['arm']==arm);latency.append(dict(arm=arm,phase=phase,id=uid,function=name,cohort=cohort,direct_native=mode,repetitions=reps,count=len(values),median_ticks=q(values,.5),p99_ticks=q(values,.99),median_ns=q(values,.5)*1e6/khz,p99_ns=q(values,.99)*1e6/khz,min_ticks=min(values),max_ticks=max(values)))
 differences=collections.defaultdict(list)
 for (arm,phase,uid,name,cohort,trial),m in pairs.items():assert set(m)=={'0','1'};differences[(arm,phase,uid,name,cohort)].append(m['0']-m['1'])
 contrast=[]
 for (arm,phase,uid,name,cohort),values in sorted(differences.items()):contrast.append(dict(arm=arm,phase=phase,id=uid,function=name,cohort=cohort,count=len(values),median_ticks=q(values,.5),p25_ticks=q(values,.25),p75_ticks=q(values,.75),p99_ticks=q(values,.99),min_ticks=min(values),max_ticks=max(values)))
 comparison=[]
 for r in latency:
  if r['arm']=='compiled' and r['phase']!='0' and r['direct_native']=='0' and r['repetitions']=='1024':
   original=next(x for x in latency if x['arm']=='native' and x['phase']==r['phase'] and x['id']==r['id'] and x['cohort']==r['cohort'] and x['direct_native']=='1' and x['repetitions']=='1024');comparison.append(dict(phase=r['phase'],id=r['id'],function=r['function'],cohort=r['cohort'],compiled_ticks=r['median_ticks'],native_separate_ticks=original['median_ticks'],difference_ticks=r['median_ticks']-original['median_ticks'],compiled_ns=r['median_ns'],native_separate_ns=original['median_ns']))
 write('latency.csv',latency);write('differences.csv',contrast);write('body-comparison.csv',comparison);write('admission.csv',admissions);write('bindings.csv',binding);write('status.csv',status);write('switches.csv',switches);write('checks.csv',checks)
 whole=[]
 for label in (['03-load'] if a.whole!='03-load' and (a.raw/'03-load/collapsed.json.gz').exists() else [])+[a.whole]:
  for mode in ['collapsed','relocated']:
   d=a.raw/label;row=json.loads(gzip.decompress((d/(mode+'.json.gz')).read_bytes()));log=gzip.decompress((d/(mode+'.verifier.gz')).read_bytes()).decode();assert row['rc']!=0
   callee=''
   match=re.search(r"Caller passes invalid args into func#\d+ \('([^']+)'\)",log)
   if match:callee=bytes.fromhex(match[1].removeprefix('__wk_btf_')).decode()
   whole.append(dict(attempt=label,final=int(label==a.whole),shape=mode,members=135,functions_including_load_root=153,result=row['rc'],processed=int(re.search(r'processed (\d+) insns',log)[1]),limit=1000000,loaded=0,published=0,first_stop='stale_operation_id' if mode=='collapsed' else 'caller_map_value_to_typed_kernel_object',callee=callee,clock_before=gzip.decompress((d/'clock-before.gz').read_bytes()).strip().decode(),clock_after=gzip.decompress((d/'clock-after.gz').read_bytes()).strip().decode()))
 write('whole-admission.csv',whole)
 log=gzip.decompress((a.raw/'attempts'/a.whole_build/'relocated.log.gz').read_bytes()).decode();write('relocations.csv',[dict(operation=n,source_btf_id=old,execution_btf_id=new) for n,old,new in re.findall(r'^relocation,([^,]+),(\d+),(\d+)$',log,re.M)])
 dis=gzip.decompress((a.raw/'set-carrier-disassembly.log.gz').read_bytes()).decode();shape=[]
 for row in csv.DictReader((HERE / 'whole-cohort.csv').open()):
  lines=[l for l in dis.splitlines() if re.search(re.escape('__SCT__set_'+row['id'])+r'(?:-|\s|$)',l)]
  if lines:shape.append(dict(id=row['id'],function=row['function'],all_trampoline_references=len(lines),e8_call_references=sum(bool(re.search(r':\s+e8 ',l)) for l in lines)))
 assert len(shape)==63 and all(r['e8_call_references']==2 for r in shape)
 write('call-shape.csv',shape)
 attempts=[dict(attempt=d.name,failed=(d/'failure.log.gz').exists(),final_timing=d.name in [a.native,a.compiled]) for d in sorted((a.raw/'attempts').iterdir())];write('attempts.csv',attempts)
 print('matching_timing_windows',dict(windows),'separate_native_cases',len(expected),'normal_global_loads',len(admissions));print('worker_calls',sum(int(r['worker_source_calls']) for r in status));print('switches',switches)
 for r in comparison:
  if r['function'] in ['__accumulate_pelt_segments','calc_load_n','to_ratio','sugov_effective_cpu_perf'] and r['cohort']=='1':print(r)
if __name__=='__main__':main()
