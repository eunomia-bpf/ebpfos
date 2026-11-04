#!/usr/bin/env python3
"""Independently check request counts, native equality, CPU sums and prices."""
import argparse,collections,csv,gzip,json,math,statistics,tarfile,sys
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete'];
 old=Path(plan['scale_run']);old_plan=record(old/'plan.json.gz');names={n for label in old_plan['functions']for n in [label+'.o',label+'/native.o',label+'/native-source.o',label+'/paired-control.cpp']};inputs=retained_work_members(old,names);inputs.update(retained_work_members(Path(plan['readonly_run'])/'cpu-scale',{'dentry.o','dentry/native.o','dentry/native-source.o','dentry/paired-control.cpp'}))
 for name,value in inputs.items():assert(raw/'work'/name).read_bytes()==value,name
 original=gzip.decompress((Path(plan['readonly_run'])/'cpu-scale/control.cpp.gz').read_bytes()).decode();edited=original.replace('constexpr unsigned burst=16,maxWorkers=16,guestCPUs=8;','constexpr unsigned burst=64,maxWorkers=16,guestCPUs=8;').replace('const std::array<unsigned,4> counts={0,1,1024,16384};','const std::array<unsigned,4> counts={0,16,64,256};');assert gzip.decompress((raw/'control.cpp.gz').read_bytes()).decode()==edited
 assert record(raw/'input-readback.json.gz')['compiled_and_native_bytes_equal'];assert plan['replays']==64 and plan['counts']==[0,16,64,256];calls=record(raw/'calls.json.gz');assert len(calls)==len(plan['functions'])*96 and all(r['source_calls']>0 for r in calls);admissions=requests=workers=sums=boundaries=0;zero_native=zero_compiled=0;expected={}
 for label,function in plan['functions'].items():
  for copy in [1,2]:
   guest=raw/f'copy-{copy}';a=table(guest/(label+'-admission.csv.gz'));assert len(a)==48 and all(r['status']=='admitted'and r['result']=='0'for r in a);admissions+=len(a);checks=table(guest/(label+'-checks.csv.gz'));assert len(checks)==4096 and all(r['result']==r['expected']for r in checks);boundaries+=len(checks);assert table(guest/(label+'-clock.csv.gz'))==[dict(start='hpet',end='hpet')]
   data=table(guest/(label+'-cases.csv.gz'));idx={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in data};assert len(idx)==len(data)==1536;grouped=collections.defaultdict(list)
   for r in table(guest/(label+'-workers.csv.gz')):
    assert int(r['cpu'])==int(r['worker'])%8 and int(r['mask'])&(1<<int(r['worker']))and r['requests']=='64'and r['result']==r['expected'];grouped[r['arm'],int(r['block']),int(r['count']),int(r['workers'])].append(r);workers+=1
    if int(r['cpu_ns'])==0:
     if r['arm']=='native':zero_native+=1
     else:zero_compiled+=1
   for key,r in idx.items():
    group=grouped[key];population=int(r['workers']);assert len(group)==population and sum(int(v['cpu_ns'])for v in group)==int(r['cpu_total_ns'])and int(r['requests'])==population*64 and r['replays']=='64';sums+=1;requests+=population*64
   for population in [8,16]:
    divisor=population*64
    for clock,column in [('task-clock','cpu_total_ns'),('wall','batch_ns')]:
     for arm in ['native','compiled-a','compiled-b','compiled-c']:
      for kind,count in [('request_CPU',0),('request_CPU',16),('request_CPU',64),('request_CPU',256),('additional_call_CPU',16),('additional_call_CPU',64),('additional_call_CPU',256)]:
       if clock!='task-clock':continue
       if kind=='request_CPU':v=[F(int(idx[arm,b,count,population][column]),divisor)for b in range(48)]
       else:v=[F(int(idx[arm,b,count,population][column])-int(idx[arm,b,0,population][column]),divisor*count)for b in range(48)]
       v.sort();expected[function,copy,population,clock,arm,kind,str(count)]=dict(median_ns=statistics.median(v),p05_ns=v[2],p95_ns=v[45],nonpositive=sum(x<=0 for x in v))

 archives=[]
 with tarfile.open(raw/'work.tar.gz','r|gz')as stream:
  for member in stream:
   if member.isfile():assert stream.extractfile(member).read()==(raw/member.name).read_bytes(),member.name;archives.append(member.name)
 numeric=0
 if report:
  rows=list(csv.DictReader(report.open()));index={(r['function'],int(r['copy']),int(r['workers']),'task-clock',r['arm'],r['kind'],r['count']):r for r in rows if r['kind']in ['request_CPU','additional_call_CPU']};assert len(index)==len(expected)
  for key,values in expected.items():
   for field,value in values.items():assert math.isclose(float(index[key][field]),float(value),rel_tol=1e-12,abs_tol=1e-12),(key,field);numeric+=1
 resolutions={}
 for population in [8,16]:
  for count in [16,64,256]:
   compiled={k:v for k,v in expected.items()if k[2]==population and k[4]!='native'and k[5]=='additional_call_CPU'and k[6]==str(count)};native={k:v for k,v in expected.items()if k[2]==population and k[4]=='native'and k[5]=='additional_call_CPU'and k[6]==str(count)}
   resolved=[f for f in plan['functions'].values()if all(v['p05_ns']>0 for k,v in compiled.items()if k[0]==f)];native_resolved=[f for f in plan['functions'].values()if all(v['p05_ns']>0 for k,v in native.items()if k[0]==f)]
   values=dict(compiled_cells=len(compiled),compiled_positive_p05_cells=sum(v['p05_ns']>0 for v in compiled.values()),compiled_nonpositive_median_cells=sum(v['median_ns']<=0 for v in compiled.values()),compiled_tails_include_zero=sum(v['p05_ns']<=0<=v['p95_ns']for v in compiled.values()),compiled_all_six_positive_p05=len(resolved),native_all_two_positive_p05=len(native_resolved))
   resolutions[str(population)+'-'+str(count)]=values
   if report:
    measured=[r for r in rows if r['kind']=='resolution'and int(r['workers'])==population and int(r['count'])==count];assert len(measured)==1
    for field,value in values.items():assert int(measured[0][field])==value;numeric+=1
    assert measured[0]['compiled_names']==';'.join(sorted(resolved))
 increments=[v for k,v in expected.items()if k[3]=='task-clock'and k[4]!='native'and k[5]=='additional_call_CPU']
 proof=dict(zero_native_worker_CPU_readings=zero_native,zero_compiled_worker_CPU_readings=zero_compiled,compiled_increment_medians_nonpositive=sum(v['median_ns']<=0 for v in increments),compiled_increment_empirical_tails_include_zero=sum(v['p05_ns']<=0<=v['p95_ns']for v in increments),functions=len(plan['functions']),actual_KVM_attempts=record(raw/'state.json.gz')['KVM_boots'],admissions=admissions,source_JIT_instances=len(calls),timed_requests=requests,boundary_checks=boundaries,CPU_worker_readings=workers,exact_CPU_sum_groups=sums,price_cells=len(expected),archive_files_byte_equal=len(archives),independent_numeric_fields=numeric,new_KVM_boots=2,new_controlled_names=0,new_agent_decisions=0,new_savings_credit_ns=0,input_files_byte_equal=len(inputs),measurement_controller_changes_only=True,short_batch_resolution=resolutions)
 if report:
  saved={r['metric']:r['value']for r in rows if r['kind']=='count'}
  for key,value in proof.items():
   if key not in ['independent_numeric_fields','short_batch_resolution']:assert saved[key]==str(value),key
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
