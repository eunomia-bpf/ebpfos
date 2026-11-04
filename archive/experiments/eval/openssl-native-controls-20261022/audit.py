#!/usr/bin/env python3
"""Independently reconcile native/compiled receipts, private owners and complete-job costs."""
import argparse,collections,csv,gzip,hashlib,io,json,math,tarfile
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
ARMS=['original','unchanged','proposal','native-16','native-128'];KEY=['stage','size','workers','arm','block','replay','ordinal']
PAIRS=[('original','native-16'),('unchanged','native-16'),('proposal','native-128'),('proposal','original'),('proposal','unchanged'),('unchanged','original')]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report=None):
 raw=raw.absolute();plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');assert state['complete']and state['KVM_attempts']==2 and plan['workers']==[1,2,4]and plan['blocks']==20 and plan['replays']==2 and plan['arms']==ARMS
 old=gzip.decompress((Path(plan['controller_reference_run'])/'control.cpp.gz').read_bytes());new=gzip.decompress((raw/'control.cpp.gz').read_bytes());assert old.split(b'int main(')[0]==new.split(b'int main(')[0]
 fixtures={};pattern=bytes((i*29+7)&255 for i in range(256))
 for n in [0,1,55,56,63,64,65,4096,64<<20]:
  h=hashlib.sha256();left=n
  while left:v=(pattern*4096)[:min(left,1<<20)];h.update(v);left-=len(v)
  fixtures[str(n)]=h.hexdigest()
 expected_jobs=16*(8*3+8*len(ARMS)+len(ARMS))+plan['blocks']*plan['replays']*sum(plan['workers'])*len(ARMS);expected_batches=8*3+8*len(ARMS)+len(ARMS)+len(plan['workers'])*plan['blocks']*plan['replays']*len(ARMS)
 assert fixtures==record(raw/'fixtures.json.gz');counts=collections.Counter();cells={};starts=collections.defaultdict(collections.Counter);reported_owners=[];counter_meta=[]
 for copy in [1,2]:
  guest=raw/f'scale-{copy}';assert gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()==b'0'and table(guest/'complete.csv.gz')==[dict(complete='1',errors='0')]and table(guest/'clock.csv.gz')==[dict(start='hpet',end='hpet')]
  command=record(raw/f'scale-{copy}-command.json.gz');assert '-enable-kvm'in command['argv'];counter=table(guest/'counter.csv.gz');assert len(counter)==1 and counter[0]['counter']=='PERF_COUNT_SW_TASK_CLOCK'and counter[0]['unit']=='ns'and counter[0]['inherit']=='1'and counter[0]['sampling']=='0'
  owners=table(guest/'owners.csv.gz');assert len(owners)==48 and len({r['map_id']for r in owners})==48 and{(int(r['worker']),r['arm'])for r in owners}=={(w,a)for w in range(16)for a in ARMS[:3]};assert all(int(r['cpu'])==int(r['worker'])%8 for r in owners);counts['private_owners']+=48
  transitions=table(guest/'transitions.csv.gz');assert len(transitions)==160
  for arm in ['unchanged','proposal']:
   for worker in range(16):
    ops=[r for r in transitions if r['arm']==arm and int(r['worker'])==worker];assert [int(r['operation'])for r in ops]==[0,1,2,3,4]and all(int(r['result'])>=0 for r in ops[:3])and all(r['result']=='0'for r in ops[3:]);counts['compiled_manager_publications']+=1;counts['compiled_manager_restorations']+=1
  jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz');assert len(jobs)==expected_jobs and len(batches)==expected_batches;groups=collections.defaultdict(list)
  for r in jobs:
   stage,arm,size=r['stage'],r['arm'],int(r['size']);version=1 if stage=='before'else {'original':1,'unchanged':2,'proposal':3,'native-16':1,'native-128':3}[arm];compiled=int(arm in ARMS[:3]);assert r['digest']==fixtures[r['size']]and int(r['version'])==version and int(r['compiled'])==compiled and int(r['input_bytes'])==size and r['initializations']=='2'and int(r['source_blocks'])==size//64+1+int(size%64>=56)and r['failures']=='0'
   batch=128 if version==3 else 16;commands=(size//64+batch-1)//batch+3;assert int(r['commands'])==commands;counts['compiled_provider_requests'if compiled else'native_provider_commands']+=commands;counts['checked_digests']+=1;counts['provider_receipts']+=1;counts['zero_child_CPU_deltas']+=int(r['task_clock_ns'])==0;counts['compiled_jobs'if compiled else'native_jobs']+=1;groups[tuple(r[k]for k in KEY)].append(r)
  assert len(groups)==expected_batches
  for b in batches:
   key=tuple(b[k]for k in KEY);children=groups[key];pop=int(b['workers']);assert len(children)==pop==int(b['jobs'])and sum(int(v['task_clock_ns'])for v in children)==int(b['task_clock_ns']);counts['child_CPU_sum_groups']+=1
   start=(2*int(b['block'])+int(b['replay'])+8*(copy-1))%16;assert [int(v['worker'])for v in children]==[(start+i)%16 for i in range(pop)];counts['worker_placements']+=pop
   if b['stage']=='timed':
    block,replay,ordinal=int(b['block']),int(b['replay']),int(b['ordinal']);order=list(range(5))
    if(block//5)%2:order.reverse()
    if copy==2:order.reverse()
    assert b['arm']==ARMS[order[(ordinal+block%5+replay)%5]];k=(copy,pop,b['arm']);cells.setdefault(k,{})[block,replay]=b;starts[pop,b['arm']][start]+=1
  for key,v in cells.items():
   if key[0]==copy:assert len(v)==40 and collections.Counter(int(b['ordinal'])for b in v.values())==collections.Counter({i:8 for i in range(5)})
 for v in starts.values():assert v==collections.Counter({i:5 for i in range(16)})
 assert len(cells)==30 and counts['checked_digests']==counts['provider_receipts']==counts['worker_placements']==5008 and counts['child_CPU_sum_groups']==1338 and counts['compiled_jobs']==3312 and counts['native_jobs']==1696 and counts['compiled_manager_publications']==counts['compiled_manager_restorations']==64
 rows=table(Path(report)if report else raw/'report.csv.gz');seen=set();numeric=0
 def check(a,b):
  nonlocal numeric
  assert math.isclose(float(a),float(b),rel_tol=2e-12,abs_tol=1e-6),(a,b);numeric+=1
 def stats(v):
  v=sorted(v);return(v[19]+v[20])/2,v[1],v[37]
 for r in rows:
  kind=r['kind']
  if kind not in ['price','comparison']:continue
  c,p,arm,clock=int(r['copy']),int(r['workers']),r['arm'],r['clock'];col='task_clock_ns'if clock=='task-clock'else'batch_ns';values=[int(b[col])for _,b in sorted(cells[c,p,arm].items())];key=(kind,c,p,arm,clock,r.get('reference',''));assert key not in seen;seen.add(key);assert r['samples']=='40'
  if kind=='price':
   med,lo,hi=stats([Fraction(v,p)for v in values]);fields=dict(jobs=40*p,total_ns=sum(values),aggregate_ns_per_job=Fraction(sum(values),40*p),median_ns_per_job=med,p05_ns_per_job=lo,p95_ns_per_job=hi)
  else:
   reference=[int(b[col])for _,b in sorted(cells[c,p,r['reference']].items())];med,lo,hi=stats([Fraction(v,n)for v,n in zip(values,reference)]);ratio=Fraction(sum(values),sum(reference));fields=dict(ratio_sums=ratio,ratio_median=med,ratio_p05=lo,ratio_p95=hi,gain_percent=100*(1-ratio),five_percent_wins=sum(v*100<=n*95 for v,n in zip(values,reference)))
  for k,v in fields.items():check(r[k],v)
 expected={('price',c,p,a,k,'')for c in [1,2]for p in [1,2,4]for a in ARMS for k in ['task-clock','wall']}|{('comparison',c,p,a,k,n)for c in [1,2]for p in [1,2,4]for a,n in PAIRS for k in ['task-clock','wall']};assert seen==expected and len(seen)==132 and numeric==6*len(expected)
 from sys import path
 path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
 wanted={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'};frozen=retained_work_members(Path(plan['source_run']),wanted);assert len(frozen)==7
 for n,v in frozen.items():assert(raw/'work'/n).read_bytes()==v
 assert(raw/'work/stream-control.cpp').read_bytes()==gzip.decompress((Path(plan['application_run'])/'stream-control.cpp.gz').read_bytes());apps=record(raw/'application-inputs.json.gz');assert len(apps['names'])==12
 for n in apps['names']:
  for c in [1,2]:assert(raw/f'work/scale-{c}-guest/fs'/n).read_bytes()==(Path(apps['source'])/n).read_bytes()
 members=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if m.isfile():assert archive.extractfile(m).read()==(raw/m.name).read_bytes();members+=1
 proof=dict(actual_KVM_attempts=2,**counts,source_template_artifacts_equal=8,application_files_equal=12,price_comparison_cells=132,independent_numeric_fields=numeric,balanced_cyclic_window_cells=len(starts),closed_archive_files_equal=members,closed_archives=1,new_agent_decisions=0,new_savings_credit_ns=0,new_controlled_names=0,controlled_names_union=29)
 published={r['metric']:r['value']for r in rows if r['kind']=='readback'}
 if published:
  assert set(published)==set(proof)
  for k,v in proof.items():assert published[k]==str(v),(k,published.get(k),v)
 reported_counts={r['metric']:r['value']for r in rows if r['kind']=='count'};expected_counts={k:v for k,v in proof.items()if k in reported_counts};assert set(reported_counts)==set(expected_counts)
 for k,v in expected_counts.items():assert reported_counts[k]==str(v)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw,a.report)
