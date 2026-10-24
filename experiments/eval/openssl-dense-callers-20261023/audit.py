#!/usr/bin/env python3
"""Independently check raw outputs, scheduling and exact cost arithmetic."""
import argparse,csv,gzip,hashlib,io,json,math,tarfile
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def q(values,p):
 values=sorted(values);at=(len(values)-1)*p;lo=at.numerator//at.denominator;hi=-(-at.numerator//at.denominator);return values[lo]+(values[hi]-values[lo])*(at-lo)
def audit(run,report_path=None):
 run=Path(run).absolute();state=record(run/'state.json.gz');assert state['complete'];plan=record(run/'plan.json.gz');report=table(Path(report_path))if report_path else table(run/'report.csv.gz');numeric=0;digest_checks=0;sum_groups=0;receipts=0;requests=0;zero=0;owners=0;positions=0;placement=0;cells={};starts=defaultdict(Counter)
 assert state['KVM_attempts']==2 and plan['concurrent_guests']==1
 intervals=[]
 for copy in [1,2]:
  begin=record(run/f'scale-{copy}-attempt.json.gz');end=record(run/f'scale-{copy}-finish.json.gz');assert begin['copy']==end['copy']==copy and begin['started_ns']<end['finished_ns'];intervals.append((begin['started_ns'],end['finished_ns']))
 assert intervals[0][1]<=intervals[1][0]
 reference=Path(plan['controller_reference_run']);controller=gzip.decompress((run/'control.cpp.gz').read_bytes());assert controller==(Path(__file__).parent/'control.cpp').read_bytes()
 fixtures={};pattern=bytes((i*29+7)&255 for i in range(256))
 for size in [0,1,55,56,63,64,65,4096,1<<20,64<<20]:
  digest=hashlib.sha256();left=size
  while left:data=(pattern*4096)[:min(left,1<<20)];digest.update(data);left-=len(data)
  fixtures[str(size)]=digest.hexdigest()
 assert fixtures==record(run/'fixtures.json.gz')==record(reference/'fixtures.json.gz')
 for copy in [1,2]:
  source=run/f'scale-{copy}';assert gzip.decompress((source/'control.rc.gz').read_bytes()).strip()==b'0';assert table(source/'complete.csv.gz')==[{'complete':'1','errors':'0'}];assert table(source/'clock.csv.gz')==[{'start':'hpet','end':'hpet'}]
  counter=table(source/'counter.csv.gz')[0];assert counter['counter']=='PERF_COUNT_SW_TASK_CLOCK'and counter['inherit']=='1'and counter['sampling']=='0'
  owner_rows=table(source/'owners.csv.gz');assert len(owner_rows)==64 and len({r['map_id']for r in owner_rows})==64;owners+=len(owner_rows)
  limits=table(source/'fd-limit.csv.gz')[0];assert int(limits['actual_soft'])>=4096 and limits['inherited_hard']==limits['actual_hard']
  assert {(int(r['worker']),r['arm'])for r in owner_rows}=={(worker,arm)for worker in range(32)for arm in ['original','proposal']}
  transitions=table(source/'transitions.csv.gz');assert len(transitions)==160 and {(int(r['worker']),int(r['operation']))for r in transitions}=={(w,op)for w in range(32)for op in range(5)}
  assert all(r['arm']=='proposal'and int(r['result'])>=0 for r in transitions)
  reported_owners=[{k:x[k]for k in ['worker','arm','map_id','cpu']}for x in report if x['kind']=='owner'and int(x['copy'])==copy];assert reported_owners==owner_rows
  for r in owner_rows:assert int(r['cpu'])==int(r['worker'])%8
  jobs=table(source/'jobs.csv.gz');batches=table(source/'batches.csv.gz');groups=defaultdict(list)
  for r in jobs:
   size=int(r['size']);arm=r['arm'];version=3 if arm=='native-128'or arm=='proposal'and r['stage']!='before'else 1
   assert r['digest']==fixtures[r['size']]and int(r['version'])==version and int(r['compiled'])==int(arm in ['original','proposal']);digest_checks+=1
   if arm!='openssl-default':
    # final() submits its one or two padding blocks in a single request.
    padding=1+int(size%64>=56);expected_blocks=size//64+padding;batch=128 if version==3 else 16;expected_commands=(size//64+batch-1)//batch+1+2
    assert int(r['input_bytes'])==size and int(r['initializations'])==2 and int(r['source_blocks'])==expected_blocks and int(r['commands'])==expected_commands and int(r['failures'])==0;receipts+=1
    if int(r['compiled']):requests+=int(r['commands'])
   zero+=int(r['task_clock_ns'])==0
   groups[tuple(r[k]for k in ['stage','size','workers','arm','block','replay','ordinal'])].append(r)
  assert len(jobs)==11552 and len(batches)==461 and len(groups)==461
  for b in batches:
   key=tuple(b[k]for k in ['stage','size','workers','arm','block','replay','ordinal']);parts=groups[key];workers=int(b['workers']);assert len(parts)==workers==int(b['jobs']);assert sum(int(r['task_clock_ns'])for r in parts)==int(b['task_clock_ns']);sum_groups+=1
   first=(2*int(b['block'])+int(b['replay'])+16*(copy-1))%32;assert [int(r['worker'])for r in parts]==[(first+i)%32 for i in range(workers)];placement+=len(parts)
   if b['stage']=='timed':
    block=int(b['block']);order=list(range(5))
    if block//5%2:order.reverse()
    if copy==2:order.reverse()
    expected=plan['arms'][order[(int(b['ordinal'])+block%5+int(b['replay']))%5]];assert b['arm']==expected
    cell=(copy,int(b['size']),workers,b['arm']);cells.setdefault(cell,{})[(block,int(b['replay']))]=b;starts[(int(b['size']),workers,b['arm'])][first]+=1
  for cell,items in cells.items():
   if cell[0]==copy:assert len(items)==40 and Counter(int(r['ordinal'])for r in items.values())==Counter({i:8 for i in range(5)});positions+=1
 for counts in starts.values():assert counts==Counter((2*b+replay+16*(copy-1))%32 for copy in[1,2]for b in range(20)for replay in[0,1])
 counts={r['metric']:r['value']for r in report if r['kind']=='count'}
 expected_counts=dict(attempted_KVM_guests=2,completed_KVM_guests=2,checked_digests=digest_checks,provider_receipts=receipts,private_owners=owners,child_counter_sum_groups=sum_groups,partial_batch_readouts=0,zero_child_task_clocks=zero,compiled_provider_requests=requests,new_agent_credit_ns=0,maximum_concurrent_guests=1)
 assert all(int(counts[k])==v for k,v in expected_counts.items())and counts['complete']=='True'
 assert Counter(r['kind']for r in report)==Counter(count=12,guest_outcome=2,owner=128,price=40,native_comparison=48,forced_gain=8,scaling=20,clock=2,protocol=4)
 def check(actual,expected):
  nonlocal numeric
  numeric+=1;assert math.isclose(float(actual),float(expected),rel_tol=2e-12,abs_tol=1e-6),(actual,str(expected))
 for r in report:
  if r['kind']not in ['price','native_comparison','forced_gain','scaling']:continue
  copy,size,workers=int(r['copy']),int(r['size']),int(r['workers']);column='batch_ns'if r['clock']=='wall'else'task_clock_ns'
  def cost(arm,fanout=workers):return {k:int(v[column])for k,v in cells[copy,size,fanout,arm].items()}
  if r['kind']=='price':
   values=cost(r['arm']);total=sum(values.values());check(r['mean_batch_ns'],Fraction(total,40));check(r['ns_per_job'],Fraction(total,40*workers));check(r['jobs_per_second'],Fraction(40*workers*10**9,total))
  elif r['kind']=='native_comparison':
   compiled,native=cost(r['arm']),cost(r['native']);ratios=[Fraction(compiled[k],native[k])for k in sorted(compiled)if native[k]];check(r['ratio'],Fraction(sum(compiled.values()),sum(native.values())));check(r['paired_median'],q(ratios,Fraction(1,2)));check(r['paired_p95'],q(ratios,Fraction(19,20)))
  elif r['kind']=='forced_gain':check(r['percent'],100*(1-Fraction(sum(cost('proposal').values()),sum(cost('original').values()))))
  else:check(r['ratio'],Fraction(workers*sum(cost(r['arm'],16).values()),16*sum(cost(r['arm']).values())))
 # The original frozen objects and clean native provider must be the ones timed.
 source=Path(plan['source_run']);wanted={'base.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'};frozen={}
 with tarfile.open(source/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if m.name in {'work/'+n for n in wanted}:frozen[Path(m.name).name]=archive.extractfile(m).read()
 assert set(frozen)==wanted
 reference_inputs={}
 with tarfile.open(reference/'work.tar.gz','r|gz')as archive:
  for member in archive:
   if member.name in {'work/'+n for n in wanted}:reference_inputs[Path(member.name).name]=archive.extractfile(member).read()
 assert reference_inputs==frozen
 applications=['openssl','ld.so','libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1']
 for name in applications:
  expected=(reference/'work/scale-1-guest/fs'/name).read_bytes()
  for copy in[1,2]:assert (run/f'work/scale-{copy}-guest/fs'/name).read_bytes()==expected
 members=0
 with tarfile.open(run/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if not m.isfile():continue
   data=archive.extractfile(m).read();p=run/m.name;assert p.is_file()and p.read_bytes()==data,m.name;members+=1
   name=Path(m.name).name
   if name in frozen:assert data==frozen[name]
 assert digest_checks==23104 and owners==128 and sum_groups==922 and receipts==18688 and placement==23104 and positions==20
 proof=dict(exact_digests=digest_checks,provider_receipts=receipts,private_owners=owners,child_counter_sum_groups=sum_groups,zero_child_task_clocks=zero,compiled_provider_requests=requests,independent_numeric_fields=numeric,worker_placements=placement,arm_position_cells=positions,balanced_cyclic_windows=len(starts),frozen_artifacts_equal=len(frozen),closed_archive_members_equal=members,application_files_byte_equal=len(applications),actual_completed_KVM_guests=2,maximum_concurrent_guests=1,guest_intervals_nonoverlapping=True,controller_source_equal=True,fixture_sets_equal=True,reference_input_artifacts_equal=len(reference_inputs),observational_schedule_comparisons=0,new_agent_credit_ns=0)
 (run/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.run,a.report)
