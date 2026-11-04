#!/usr/bin/env python3
"""Read raw counter snapshots, retain anomalies, and reconcile every worker/group."""
import argparse,collections,csv,gzip,io,json,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
U64=(1<<64)-1
CELL_FIELDS=['worker_readings','zero_value','zero_running','zero_enabled','negative_value','negative_running','negative_enabled','zero_value_running_positive','zero_value_running_zero','zero_value_running_negative','zero_value_all_clocks_zero','zero_value_enabled_positive','value_delta_ns','running_delta_ns','enabled_delta_ns']
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def csv_bytes(rows):
 fields=list(dict.fromkeys(k for r in rows for k in r));out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return out.getvalue().encode()
def audit(raw,report=None):
 state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');assert state['complete']and state['KVM_boots']==2;old=Path(plan['scale_run']);old_plan=record(old/'plan.json.gz');names={n for label in old_plan['functions']for n in [label+'.o',label+'/native.o',label+'/native-source.o',label+'/paired-control.cpp']};inputs=retained_work_members(old,names);inputs.update(retained_work_members(Path(plan['readonly_run'])/'cpu-scale',{'dentry.o','dentry/native.o','dentry/native-source.o','dentry/paired-control.cpp'}));short=Path(plan['source_short_run']);prior_inputs=retained_work_members(short,set(inputs))
 for n,b in inputs.items():assert(raw/'work'/n).read_bytes()==b==prior_inputs[n],n
 cells=collections.defaultdict(lambda:{k:0 for k in CELL_FIELDS});intervals=[];admissions=boundaries=requests=sums=readings=0;zero_native=zero_compiled=0;zero_running_positive=zero_all_clocks=zero_enabled_positive=negative=anomalous=0;example_counts=collections.Counter()
 for label,function in plan['functions'].items():
  for copy in [1,2]:
   guest=raw/f'copy-{copy}';a=table(guest/(label+'-admission.csv.gz'));assert len(a)==48 and all(r['status']=='admitted'and r['result']=='0'for r in a);admissions+=len(a);checks=table(guest/(label+'-checks.csv.gz'));assert len(checks)==4096 and all(r['result']==r['expected']for r in checks);boundaries+=len(checks);assert table(guest/(label+'-clock.csv.gz'))==[dict(start='hpet',end='hpet')];assert table(guest/(label+'-counter-format.csv.gz'))==[dict(counter='PERF_COUNT_SW_TASK_CLOCK',read_format='3',bytes='24',fields='value;time_enabled;time_running')]
   cases=table(guest/(label+'-cases.csv.gz'));idx={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases};assert len(idx)==len(cases)==1536;groups=collections.defaultdict(lambda:[0,0,0]);seen=set()
   for r in table(guest/(label+'-workers.csv.gz')):
    arm=r['arm'];block,count,pop,worker=map(int,[r['block'],r['count'],r['workers'],r['worker']]);assert int(r['cpu'])==worker%8 and int(r['mask'])&(1<<worker)and r['requests']=='64'and r['result']==r['expected'];key=arm,block,count,pop;assert(*key,worker)not in seen;seen.add((*key,worker));assert key in idx
    d={name:int(r[name+'_after'])-int(r[name+'_before'])for name in ['value','enabled','running']};assert int(r['cpu_ns'])==d['value']&U64;g=groups[key];g[0]+=1;g[1]+=int(r['cpu_ns']);g[2]=max(g[2],int(r['cpu_ns']));readings+=1
    c=cells[function,copy,pop,arm,count];c['worker_readings']+=1
    for name in ['value','enabled','running']:c['zero_'+name]+=int(d[name]==0);c['negative_'+name]+=int(d[name]<0);c[name+'_delta_ns']+=d[name]
    if d['value']==0:
     category='positive'if d['running']>0 else'zero'if d['running']==0 else'negative';c['zero_value_running_'+category]+=1;zero_running_positive+=int(d['running']>0);all_zero=int(d['enabled']==d['running']==0);enabled_positive=int(d['enabled']>0);c['zero_value_all_clocks_zero']+=all_zero;c['zero_value_enabled_positive']+=enabled_positive;zero_all_clocks+=all_zero;zero_enabled_positive+=enabled_positive
     if arm=='native':zero_native+=1
     else:zero_compiled+=1
    negative+=int(any(v<0 for v in d.values()))
    if d['value']==0 or any(v<0 for v in d.values()):
     anomalous+=1;category='negative-'+ '-'.join(k for k,v in d.items()if v<0)if any(v<0 for v in d.values())else'zero-running-'+('positive'if d['running']>0 else'zero'if d['running']==0 else'negative');group='native'if arm=='native'else'compiled';sample_key=function,group,category
     if example_counts[sample_key]<3:intervals.append(dict(kind='counter_example',function=function,copy=copy,category=category,arm_group=group,**r,value_delta_ns=d['value'],enabled_delta_ns=d['enabled'],running_delta_ns=d['running']));example_counts[sample_key]+=1
   for key,r in idx.items():
    n,total,maximum=groups[key];assert n==int(r['workers'])and total&U64==int(r['cpu_total_ns'])and maximum==int(r['cpu_max_ns'])and int(r['requests'])==n*64 and r['replays']=='64';sums+=1;requests+=n*64
 calls=record(raw/'calls.json.gz');assert len(calls)==2688 and all(r['source_calls']>0 for r in calls);assert readings==1032192 and sums==86016 and requests==66060288 and admissions==2688 and boundaries==229376
 rows=[dict(kind='counter_cell',function=k[0],copy=k[1],workers=k[2],arm=k[3],count=k[4],**v)for k,v in sorted(cells.items())]+intervals;archives=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as stream:
  for member in stream:
   if member.isfile():assert stream.extractfile(member).read()==(raw/member.name).read_bytes();archives+=1
 proof=dict(actual_KVM_attempts=2,admissions=admissions,source_JIT_instances=len(calls),timed_requests=requests,boundary_checks=boundaries,worker_counter_intervals=readings,exact_CPU_sum_groups=sums,counter_cells=len(cells),zero_native_value_deltas=zero_native,zero_compiled_value_deltas=zero_compiled,zero_value_running_positive=zero_running_positive,zero_value_all_clocks_zero=zero_all_clocks,zero_value_enabled_positive=zero_enabled_positive,intervals_with_negative_delta=negative,anomalous_worker_intervals=anomalous,example_intervals=len(intervals),input_files_byte_equal=len(inputs),archive_files_byte_equal=archives,counter_read_bytes=24,new_controlled_names=0,new_prices=0,new_agent_decisions=0,new_savings_credit_ns=0)
 numeric=0
 if report:
  published=list(csv.DictReader(report.open()));actual=[r for r in published if r['kind']in ['counter_cell','counter_example']];assert len(actual)==len(rows)
  for a,b in zip(actual,rows):
   for key,value in b.items():
    assert a[key]==str(value),(key,a[key],value)
    try:int(value);numeric+=1
    except(ValueError,TypeError):pass
  counts={r['metric']:r['value']for r in published if r['kind']=='count'}
  for key,value in proof.items():assert counts[key]==str(value),key
  assert {r['kind']for r in published}=={'count','counter_cell'}|({'counter_example'}if intervals else set())
 proof['independent_numeric_fields']=numeric;(raw/'audited-counters.csv.gz').write_bytes(gzip.compress(csv_bytes(rows)));(raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
