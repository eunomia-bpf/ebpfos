#!/usr/bin/env python3
"""Independently reconcile counter-free interleaved Git receipts, order and paired wall arithmetic."""
import argparse,collections,csv,gzip,io,itertools,json,math,statistics,sys,tarfile
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete']and record(raw/'state.json.gz')['KVM_boots']==2 and plan['workers']==[32]and plan['blocks']==120 and plan['task_clock']is False and plan['max_callers']==32 and plan['replays']==1
 sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
 expected_inputs=retained_work_members(Path(plan['source_run']),{'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','native-source.o'});assert len(expected_inputs)==7
 for n,v in expected_inputs.items():assert(raw/'work'/n).read_bytes()==v
 # The public application/native inputs remain the ones used in the preceding matched trial.
 old=Path(plan.get('baseline_run',str(ROOT/'results/wk-git-crc-heldout-native-20261023-01')))
 # Transport inputs live inside each retained initramfs; the preceding trial already archived them there.
 native_artifacts=['candidate-native.o','wkcrc.so','wkcrc-original.so','candidate.cpp','provider.cpp','test_native.cpp']
 for n in native_artifacts:assert(raw/'work'/n).read_bytes()==(old/'work'/n).read_bytes()
 applications=0
 for n in ['git','ld.so','libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:
  prior=old/'work/heldout-1-guest/fs'/n;assert prior.exists()and(raw/'work/heldout-1-guest/fs'/n).read_bytes()==prior.read_bytes()and(raw/'work/heldout-2-guest/fs'/n).read_bytes()==prior.read_bytes();applications+=1
 fixture=record(raw/'pack-fixtures.json.gz')['heldout'];heldout=Path(plan['heldout_run']);fixture_bytes=retained_work_members(heldout,{'heldout.pack','heldout.expected.idx','heldout.expected.hash'})
 for n,v in fixture_bytes.items():assert(raw/'work'/n).read_bytes()==v
 assert record(raw/'fixture-disjointness.json.gz')==record(heldout/'fixture-disjointness.json.gz')
 t=gzip.decompress((raw/'previous-controller.cpp.gz').read_bytes()).decode();start=t.index('static int child_counter(');end=t.index('int main(',start);t=t[:start]+t[end:]
 for x in ['#include <linux/perf_event.h>\n','#include <sys/ioctl.h>\n','#include <sys/syscall.h>\n']:t=t.replace(x,'')
 t='\n'.join(x for x in t.split('\n')if not x.startswith(' inheritance_probe();')and not x.startswith(' std::ofstream("/output/cpu-counter.csv")')and not x.startswith('  for(unsigned slot=0;slot<workers;++slot){counters[slot]=child_counter'))
 t=t.replace(',task_clock_ns\\n','\\n').replace('std::array<int,32> counters; counters.fill(-1);std::array<unsigned long long,32> task_clocks={};','')
 start=t.index('unsigned long long total_cpu=0;');end=t.index('batches<<stage',start);t=t[:start]+t[end:];t=t.replace("<<','<<workers<<','<<total_cpu","<<','<<workers").replace("<<','<<packs[pack]<<','<<task_clocks[slot]","<<','<<packs[pack]")
 t=t.replace(' const std::array<std::string,1> packs=',' std::ofstream("/output/instrumentation.csv")<<"task_clock_counters,inheritance_probe\\n0,0\\n";\n const std::array<std::string,1> packs=')
 t=t.replace('std::array<unsigned,3> fanouts={8,16,32}','std::array<unsigned,1> fanouts={32}').replace('block<24','block<120').replace('auto base=orders[block]','auto base=orders[block%24]');assert 'task_clock'not in t.replace('task_clock_counters','')and 'perf_event_open'not in t
 assert t==gzip.decompress((raw/'control.cpp.gz').read_bytes()).decode()
 match={'original':'native-original','selected':'native-candidate','native-original':'native-original','native-candidate':'native-candidate'};arms=plan['arms'];perms=list(itertools.permutations(arms));index={};jobs_read=boundaries=cpu_groups=zeros=compiled_requests=owners_read=0
 for copy in [1,2]:
  g=raw/f'heldout-{copy}';assert gzip.decompress((g/'control.rc.gz').read_bytes()).strip()==b'0'and gzip.decompress((g/'native-differential.rc.gz').read_bytes()).strip()==b'0'and table(g/'native-differential.csv.gz')==[dict(cases='2624',errors='0')];assert table(g/'capacity.csv.gz')==[dict(online_cpus='8',max_callers='32')]and table(g/'clock.csv.gz')==[dict(start='hpet',end='hpet')]
  assert table(g/'instrumentation.csv.gz')==[dict(task_clock_counters='0',inheritance_probe='0')]and not(g/'cpu-inheritance-probe.csv.gz').exists()and not(g/'cpu-counter.csv.gz').exists()
  owner=table(g/'owners.csv.gz');assert len(owner)==64 and len({x['map_id']for x in owner})==64 and {(int(x['worker']),x['arm'],int(x['cpu']))for x in owner}=={(w,a,w%8)for w in range(32)for a in ['original','selected']};owners_read+=len(owner)
  for w in range(32):
   checks=table(g/f'checks-{w}.csv.gz');assert len(checks)==120 and all(x['expected']==x['result']and x['version']==('3'if x['phase']=='proposal'else'1')for x in checks);boundaries+=len(checks)
   t=table(g/f'transitions-{w}.csv.gz');assert [(x['phase'],x['operation'])for x in t]==[('proposal',str(i))for i in [0,1,2]]+[('restore',str(i))for i in [3,4]]
   for phase in ['proposal','restore']:
    p=[x for x in t if x['phase']==phase];assert len({(x['crc'],x['calls'])for x in p})==1 and all(int(x['result'])>=0 and(phase!='restore'or x['result']=='0')for x in p)
  batches=table(g/'batches.csv.gz');jobs=table(g/'jobs.csv.gz');assert len(jobs)==15488 and len(batches)==484
  key=lambda x:tuple(x[k]for k in ['stage','workers','arm','block','replay','ordinal']);by=collections.defaultdict(list)
  for x in jobs:
   assert x['hash']==fixture['expected_hash']and x['index_match']=='1'and int(x['index_bytes'])==fixture['index_bytes']and x['pack']=='heldout';assert int(x['compiled'])==int(x['arm']in ['original','selected'])and int(x['version'])==(3 if x['arm']=='selected'else 1);assert all(int(x[k])>0 for k in ['calls','bytes','commands']);by[key(x)].append(x);assert 'task_clock_ns'not in x;compiled_requests+=int(x['commands'])*int(x['compiled'])
  expected=[('warmup','32',a,'0','0',str(i))for i,a in enumerate(arms)]
  for pop in [32]:
   for b in range(120):
    order=perms[b%24][::1 if copy==1 else-1];expected.extend(('timed',str(pop),a,str(b),'0',str(i))for i,a in enumerate(order))
  assert[key(x)for x in batches]==expected and len(by)==len(batches)
  frequency=collections.Counter()
  for x in batches:
   pop=int(x['workers']);b=int(x['block']);part=by[key(x)];assert len(part)==pop and {int(y['worker'])for y in part}=={(4*b+s)%32 for s in range(pop)}and 'task_clock_ns'not in x and int(x['batch_ns'])>0 and int(x['jobs'])==pop
   if x['stage']=='timed':
    for y in part:frequency[pop,x['arm'],int(y['worker'])]+=1
    index[copy,pop,x['arm'],b]=x
  assert all(frequency[p,a,w]==120 for p in [32]for a in arms for w in range(32));jobs_read+=len(jobs)
 rows=table(Path(report)if report else raw/'report.csv.gz');seen=set();numeric=0
 def check(row,fields):
  nonlocal numeric
  for k,v in fields.items():assert math.isclose(float(row[k]),float(v),rel_tol=2e-12,abs_tol=1e-8),(row['kind'],k,row[k],v);numeric+=1
 def series(copy,pop,arm,clock):return [int(index[copy,pop,arm,b]['task_clock_ns'if clock=='CPU'else'batch_ns'])for b in range(120)]
 def quant(v,p):return sorted(v)[math.ceil(p*len(v))-1]
 for x in rows:
  kind=x['kind']
  assert all('CPU_ns'not in k and 'task_clock_ns'not in k for k in x)
  if kind=='count':continue
  c=int(x['copy']);clock=x['clock'];arm=x['arm'];assert clock=='wall'and c in [1,2]
  if kind=='price':
   p=int(x['workers']);v=series(c,p,arm,clock);key=kind,c,p,clock,arm;check(x,dict(batches=120,jobs=120*p,total_ns=sum(v),ns_per_job=F(sum(v),120*p),median_batch_ns=statistics.median(v),p05_batch_ns=quant(v,.05),p95_batch_ns=quant(v,.95)))
   if clock=='wall':check(x,dict(jobs_per_second=F(120*p*10**9,sum(v))))
   else:assert x['jobs_per_second']==''
  elif kind=='matched_comparison':
   p=int(x['workers']);assert x['native']==match[arm]and x['algorithm_matched']=='1'and arm in ['original','selected'];a=series(c,p,arm,clock);b=series(c,p,match[arm],clock);ratio=[F(l,r)for l,r in zip(a,b)];extra=[F(l-r,p)for l,r in zip(a,b)];key=kind,c,p,clock,arm;check(x,dict(ratio=F(sum(a),sum(b)),extra_ns_per_job=F(sum(a)-sum(b),120*p),paired_ratio_median=statistics.median(ratio),paired_ratio_p05=quant(ratio,.05),paired_ratio_p95=quant(ratio,.95),paired_excess_p05_ns=quant(extra,.05),paired_excess_p95_ns=quant(extra,.95),nonpositive_excess_windows=sum(v<=0 for v in extra),paired_windows=120))
  elif kind=='algorithm_gain':
   p=int(x['workers']);key=kind,c,p,clock;check(x,dict(compiled_gain=1-F(sum(series(c,p,'selected',clock)),sum(series(c,p,'original',clock))),native_gain=1-F(sum(series(c,p,'native-candidate',clock)),sum(series(c,p,'native-original',clock))),agent_credit_ns=0))
  elif kind=='matched_window':
   assert clock=='wall'
   p=int(x['workers']);b=int(x['block']);assert p==32 and 0<=b<120 and arm in ['original','selected']and x['native']==match[arm]
   left=int(index[c,p,arm,b]['batch_ns']);right=int(index[c,p,match[arm],b]['batch_ns']);key=kind,c,p,clock,arm,b;check(x,dict(compiled_ns=left,native_ns=right,ratio=F(left,right),extra_ns_per_job=F(left-right,p)))
  else:raise AssertionError(kind)
  assert key not in seen;seen.add(key)
 expected={(k,c,p,t,a)for k,aset in [('price',arms),('matched_comparison',['original','selected'])]for c in [1,2]for p in [32]for t in ['wall']for a in aset}|{('algorithm_gain',c,p,t)for c in [1,2]for p in [32]for t in ['wall']}|{('matched_window',c,32,'wall',a,b)for c in [1,2]for a in ['original','selected']for b in range(120)};assert seen==expected
 members=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as archive:
  for member in archive:
   if member.isfile():assert archive.extractfile(member).read()==(raw/member.name).read_bytes();members+=1
 proof=dict(actual_KVM_attempts=2,checked_Git_outputs=jobs_read,CRC_boundaries=boundaries,private_owners=owners_read,compiled_provider_requests=compiled_requests,exact_CPU_sum_groups=cpu_groups,zero_child_CPU_deltas=zeros,input_artifacts_byte_equal=7,application_files_byte_equal=applications,native_artifacts_byte_equal=6,fixture_files_byte_equal=3,heldout_objects=32,all_owners_equally_used=True,native_differential_cases=5248,matched_comparison_rows=4,matched_paired_windows=480,price_rows=8,algorithm_gain_rows=2,scaling_rows=0,CPU_cost_measured=False,independent_numeric_fields=numeric,closed_archive_files_equal=members,closed_archives=1,new_agent_decisions=0,new_savings_credit_ns=0,new_controlled_names=0)
 assert(jobs_read,boundaries,owners_read,cpu_groups)==(30976,7680,128,0)
 published={x['metric']:x['value']for x in rows if x['kind']=='count'}
 if published:assert published=={k:str(v)for k,v in proof.items()}
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
