#!/usr/bin/env python3
"""Check native execution and both complete-future cost references independently."""
import argparse,collections,csv,gzip,io,json,math,statistics,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');assert state['complete']and state['KVM_boots']==2 and plan['callers']==32 and plan['future_jobs']==16384 and plan['batches']==512 and[(x['copy'],x['arm'])for x in plan['cases']]==[(1,1),(1,0)]
 sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
 native=retained_work_members(Path(plan['native_source_run']),{'wkcrc-original.so','wkcrc.so','test-native','native-source.o','candidate-native.o','provider.cpp','candidate.cpp'})
 for n,v in native.items():assert(raw/'work'/n).read_bytes()==v
 fixtures=retained_work_members(Path(plan['agent_run']),{'heldout'+s for s in ['.pack','.expected.idx','.expected.hash']})
 for n,v in fixtures.items():assert(raw/'work'/n).read_bytes()==v
 previous_reference=Path(plan['previous_native_run']);prior_rows=table(raw/'previous-reference-report.csv.gz');assert(raw/'previous-reference-report.csv.gz').read_bytes()==(previous_reference/'report.csv.gz').read_bytes()and len(prior_rows)==90
 previous=Path(plan['agent_run']);assert(raw/'agent-report.csv.gz').read_bytes()==(previous/'report.csv.gz').read_bytes();assert record(raw/'agent-controls.json.gz')==record(previous/'independent-controls.json.gz');agentrows=table(raw/'agent-report.csv.gz');agentplan=record(raw/'agent-plan.json.gz');applications=['git','ld.so','libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1'];fixture=record(raw/'fixtures.json.gz')['heldout'];prices={};comparisons=[];jobs_read=cpu_groups=cpu_readings=zero_cpu=native_calls=native_commands=native_cases=0
 assert gzip.decompress((raw/'control.cpp.gz').read_bytes())==gzip.decompress((raw/'previous-controller.cpp.gz').read_bytes())and 'perf_event_open'not in gzip.decompress((raw/'control.cpp.gz').read_bytes()).decode()
 for case in plan['cases']:
  label=case['label'];copy,arm=case['copy'],case['arm'];algorithm='native-candidate'if arm else'native-original';g=raw/label
  for f in ['control.rc.gz','native-differential.rc.gz']:assert gzip.decompress((g/f).read_bytes()).strip()==b'0'
  assert table(g/'complete.csv.gz')==[dict(complete='1',errors='0')]and table(g/'clock.csv.gz')==[dict(start='hpet',end='hpet')]and table(g/'capacity.csv.gz')==[dict(online_cpus='8',callers='32')]
  limits=table(g/'fd-limit.csv.gz');assert len(limits)==1 and limits[0]['actual_soft']==limits[0]['actual_hard']=='4096'and limits[0]['actual_hard']==limits[0]['inherited_hard']
  assert table(g/'algorithm.csv.gz')==[dict(copy=str(copy),algorithm=algorithm,callers='32',future_jobs='16384',batches='512')]
  assert table(g/'instrumentation.csv.gz')==[dict(task_clock_counters='0',inheritance_probe='0')]and not(g/'cpu-inheritance-probe.csv.gz').exists()and not(g/'cpu-counter.csv.gz').exists()
  differential=table(g/'native-differential.csv.gz');assert differential==[dict(cases='2624',errors='0')];native_cases+=2624
  for name in applications:assert(raw/'work'/(label+'-guest/fs')/name).read_bytes()==(previous/'work/copy-1-agent-guest/fs'/name).read_bytes()
  jobs=table(g/'jobs.csv.gz');batches=table(g/'batches.csv.gz');assert len(jobs)==16384 and len(batches)==512;group=collections.defaultdict(list)
  for j in jobs:
   assert j['stage']=='timed'and j['workers']=='32'and j['arm']==algorithm and j['replay']==j['ordinal']=='0'and j['compiled']=='0'and j['version']=='1'and j['pack']=='heldout'and j['hash']==fixture['expected_hash']and j['index_match']=='1'and int(j['index_bytes'])==fixture['index_bytes']and all(int(j[k])>0 for k in ['calls','bytes','commands'])and 'task_clock_ns'not in j
   group[int(j['block'])].append(j);native_calls+=int(j['calls']);native_commands+=int(j['commands'])
  assert [(int(j['block']),int(j['worker']))for j in jobs]==[(block,w)for block in range(512)for w in(range(32)if copy==1 else reversed(range(32)))]
  for block,row in enumerate(batches):
   part=group[block];assert row['stage']=='timed'and row['workers']=='32'and row['arm']==algorithm and int(row['block'])==block and row['replay']==row['ordinal']=='0'and row['jobs']=='32'and len(part)==32 and int(row['batch_ns'])>0 and 'task_clock_ns'not in row
  wall=[int(j['batch_ns'])for j in batches];elapsed=record(raw/(label+'-elapsed.json.gz'))['ns'];assert elapsed>=sum(wall);prices[label]=dict(kind='native',label=label,copy=copy,algorithm=algorithm,jobs=16384,batches=512,guest_ns=elapsed,production_ns=sum(wall),mean_wall_ns_per_job=sum(wall)/16384,median_batch_ns=statistics.median(wall),p05_batch_ns=sorted(wall)[25],p95_batch_ns=sorted(wall)[486]);jobs_read+=len(jobs)
 members=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if m.isfile():assert archive.extractfile(m).read()==(raw/m.name).read_bytes();members+=1
 proof=dict(CPU_cost_measured=False,controller_unchanged=True,actual_KVM_attempts=2,completed_guests=2,checked_Git_outputs=jobs_read,native_algorithm_differential_cases=native_cases,child_CPU_readings=cpu_readings,exact_CPU_sum_groups=cpu_groups,zero_child_CPU_readings=zero_cpu,native_provider_requests=native_commands,native_public_crc_calls=native_calls,native_artifacts_byte_equal=7,fixture_files_byte_equal=3,application_files_byte_equal=11,retained_agent_futures=1,retained_agent_report_rows=len(agentrows),retained_prior_native_guests=2,retained_prior_report_rows=len(prior_rows),closed_archive_files_equal=members,closed_archives=1,new_BPF_loads=0,new_agent_decisions=0,new_candidates=0,new_controlled_names=0,new_savings_credit_ns=0)
 assert jobs_read==32768 and cpu_readings==0 and cpu_groups==0 and native_cases==5248
 report_path=Path(report)if report else raw/'report.csv.gz'
 if report_path.exists():
  rows=table(report_path);assert {x['metric']:x['value']for x in rows if x['kind']=='count'}=={k:str(v)for k,v in proof.items()};found=[x for x in rows if x['kind']=='native'];assert len(found)==2
  for row in found:
   assert 'CPU_ns'not in row and 'mean_CPU_ns_per_job'not in row
   for k,v in prices[row['label']].items():assert row[k]==v if isinstance(v,str)else math.isclose(float(row[k]),v,rel_tol=2e-12,abs_tol=1e-7)
  reference=[{k:(row[k][6:]if k=='kind'else row[k])for k in agentrows[0]}for row in rows if row['kind'].startswith('agent_')];assert reference==agentrows
  if(raw/'initial-readback-clock.json.gz').exists():
   shared=record(raw/'preparation.json.gz')['ns'];closed=record(raw/'supervisor-exit.json.gz')['elapsed_ns']+record(raw/'initial-readback-clock.json.gz')['ns'];remainder=closed-shared-sum(x['guest_ns']for x in prices.values());assert remainder>=0;cost=dict(shared_preparation_ns=shared,whole_native_study_ns=closed,whole_study_archive_readback_remainder_ns=remainder,new_savings_credit_ns=0);assert {x['metric']:int(x['value'])for x in rows if x['kind']=='cost'}==cost
   comparison=[x for x in rows if x['kind']=='comparison'];assert len(comparison)==2
   for case in plan['cases']:
    native=prices[case['label']];copy,arm=case['copy'],case['arm'];prefix='';retained={x['metric']:int(x['value'])for x in agentrows if x['kind']==prefix+'cost'};decision=next(x for x in agentrows if x['kind']==prefix+'decision');assert decision['future_jobs']=='16384';keep=int(decision['keep_reuse'])
    for mode in ['agent','control']:
     if arm!=(keep if mode=='agent'else 0):continue
     row=next(x for x in comparison if x['label']==case['label']and x['compiled_mode']==mode);production=next(x for x in agentrows if x['kind']==prefix+'production'and x['mode']==mode);native_full=shared+native['guest_ns']+remainder;compiled_full=retained['standalone_'+mode+'_ns'];fields=dict(copy=copy,algorithm=native['algorithm'],compiled_mode=mode,algorithm_matched=int(arm==(keep if mode=='agent'else 0)),compiled_standalone_ns=compiled_full,compiled_production_ns=int(production['total_ns']),native_standalone_ns=native_full,native_production_ns=native['production_ns'],full_ratio=compiled_full/native_full,production_wall_ratio=int(production['total_ns'])/native['production_ns'],full_excess_ns=compiled_full-native_full)
     for k,v in fields.items():assert row[k]==v if isinstance(v,str)else math.isclose(float(row[k]),v,rel_tol=2e-12,abs_tol=1e-7),(k,row[k],v)
 if report_path.exists():
  old=[{key:('previous_'+value if key=='kind'else value)for key,value in source_row.items()}for source_row in prior_rows];found=[x for x in rows if x['kind'].startswith('previous_')];assert len(found)==len(old)
  for a,b in zip(old,found):
   for key,value in a.items():assert b[key]==value
  if(raw/'initial-readback-clock.json.gz').exists():
   combined=[x for x in rows if x['kind']in ['comparison','previous_comparison']];assert len(combined)==4;summary=[x for x in rows if x['kind']=='reference_repeats'];assert len(summary)==1;entry=summary[0]
   for mode,prefix in [('agent','agent'),('control','control')]:
    for column,label in [('full_ratio','full_ratio')]+([('production_wall_ratio','production_ratio')]if mode=='agent'else[]):
     v=[float(x[column])for x in combined if x['compiled_mode']==mode];assert len(v)==2
     for suffix,expected in [('min',min(v)),('max',max(v))]:assert math.isclose(float(entry[prefix+'_'+label+'_'+suffix]),expected,rel_tol=2e-12)
   retained={x['metric']:int(x['value'])for x in agentrows if x['kind']=='cost'};assert entry['native_future_references']=='4'and entry['retained_agent_futures']=='1'and entry['new_agent_decisions']=='0'and int(entry['retained_standalone_benefit_ns'])==retained['standalone_control_minus_agent_ns']
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
