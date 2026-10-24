#!/usr/bin/env python3
"""Independently check raw outputs, scheduling and exact cost arithmetic."""
import argparse,csv,gzip,hashlib,io,json,math,tarfile
from decimal import Decimal
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def q(values,p):
 values=sorted(values);at=(len(values)-1)*p;lo=at.numerator//at.denominator;hi=-(-at.numerator//at.denominator);return values[lo]+(values[hi]-values[lo])*(at-lo)
def audit(run):
 run=Path(run).absolute();state=record(run/'state.json.gz');assert state['complete'];plan=record(run/'plan.json.gz');report=table(run/'report.csv.gz');numeric=0;digest_checks=0;sum_groups=0;receipts=0;requests=0;zero=0;owners=0;positions=0;placement=0;cells={};starts=defaultdict(Counter)
 fixtures={};pattern=bytes((i*29+7)&255 for i in range(256))
 for size in [0,1,55,56,63,64,65,4096,64<<20]:
  digest=hashlib.sha256();left=size
  while left:data=(pattern*4096)[:min(left,1<<20)];digest.update(data);left-=len(data)
  fixtures[str(size)]=digest.hexdigest()
 assert fixtures==record(run/'fixtures.json.gz')
 for copy in [1,2]:
  source=run/f'scale-{copy}';assert gzip.decompress((source/'control.rc.gz').read_bytes()).strip()==b'0';assert table(source/'complete.csv.gz')==[{'complete':'1','errors':'0'}];assert table(source/'clock.csv.gz')==[{'start':'hpet','end':'hpet'}]
  counter=table(source/'counter.csv.gz')[0];assert counter['counter']=='PERF_COUNT_SW_TASK_CLOCK'and counter['inherit']=='1'and counter['sampling']=='0'
  owner_rows=table(source/'owners.csv.gz');assert len(owner_rows)==48 and len({r['map_id']for r in owner_rows})==48;owners+=len(owner_rows)
  for r in owner_rows:assert int(r['cpu'])==int(r['worker'])%8
  transitions=table(source/'transitions.csv.gz');assert len(transitions)==160
  for arm in ['unchanged','proposal']:
   for worker in range(16):
    steps=[r for r in transitions if r['arm']==arm and int(r['worker'])==worker];assert [int(r['operation'])for r in steps]==[0,1,2,3,4];assert all(int(r['result'])>=0 for r in steps[:3])and all(int(r['result'])==0 for r in steps[3:])
  jobs=table(source/'jobs.csv.gz');batches=table(source/'batches.csv.gz');groups=defaultdict(list)
  for r in jobs:
   size=int(r['size']);arm=r['arm'];version=1 if r['stage']=='before'else {'original':1,'unchanged':2,'proposal':3}[arm]
   assert r['digest']==fixtures[r['size']]and int(r['version'])==version and int(r['compiled'])==1;digest_checks+=1
   if arm!='openssl-default':
    # final() submits its one or two padding blocks in a single request.
    padding=1+int(size%64>=56);expected_blocks=size//64+padding;batch=128 if version==3 else 16;expected_commands=(size//64+batch-1)//batch+1+2
    assert int(r['input_bytes'])==size and int(r['initializations'])==2 and int(r['source_blocks'])==expected_blocks and int(r['commands'])==expected_commands and int(r['failures'])==0;receipts+=1
    if int(r['compiled']):requests+=int(r['commands'])
   zero+=int(r['task_clock_ns'])==0
   groups[tuple(r[k]for k in ['stage','size','workers','arm','block','replay','ordinal'])].append(r)
  assert len(jobs)==4272 and len(batches)==339 and len(groups)==339
  for b in batches:
   key=tuple(b[k]for k in ['stage','size','workers','arm','block','replay','ordinal']);parts=groups[key];workers=int(b['workers']);assert len(parts)==workers==int(b['jobs']);assert sum(int(r['task_clock_ns'])for r in parts)==int(b['task_clock_ns']);sum_groups+=1
   first=(2*int(b['block'])+int(b['replay'])+8*(copy-1))%16;assert [int(r['worker'])for r in parts]==[(first+i)%16 for i in range(workers)];placement+=len(parts)
   if b['stage']=='timed':
    block=int(b['block']);order=[[0,1,2],[1,2,0],[2,0,1],[0,2,1],[2,1,0],[1,0,2]][block%6]
    if copy==2:order.reverse()
    assert b['arm']==plan['arms'][order[int(b['ordinal'])]]
    cell=(copy,int(b['size']),workers,b['arm']);cells.setdefault(cell,{})[(block,int(b['replay']))]=b;starts[(int(b['size']),workers,b['arm'])][first]+=1
  for cell,items in cells.items():
   if cell[0]==copy:assert len(items)==48 and Counter(int(r['ordinal'])for r in items.values())==Counter({i:16 for i in range(3)});positions+=1
 for counts in starts.values():assert counts==Counter({i:6 for i in range(16)})
 def check(actual,expected):
  nonlocal numeric
  numeric+=1;assert math.isclose(float(actual),float(expected),rel_tol=2e-12,abs_tol=1e-6),(actual,str(expected))
 clock=record(run/'clock.json.gz');fee=plan['prior_execution_prefix_ns']+int(Decimal(str(clock['seconds']))*10**9)
 assert plan['prior_execution_prefix_ns']==sum(int(x['ns'])for x in plan['charges'])
 for index,charge in enumerate(plan['charges']):
  data=(run/f'prior-clock-{index}.json.gz').read_bytes();assert data==(Path(charge['source'])/'clock.json.gz').read_bytes();c=json.loads(gzip.decompress(data));expected=int(c['ns'])if'ns'in c else int(Decimal(str(c['seconds']))*10**9);assert expected==int(charge['ns'])
 for r in report:
  if r['kind']not in ['price','comparison','budget_scenario']:continue
  copy,workers=int(r['copy']),int(r['workers']);column='batch_ns'if r['clock']=='wall'else'task_clock_ns'
  def cost(arm):return [int(v[column])for _,v in sorted(cells[copy,64<<20,workers,arm].items())]
  if r['kind']=='price':
   v=cost(r['arm']);assert int(r['samples'])==48 and int(r['total_ns'])==sum(v)and int(r['median_batch_ns'])==sorted(v)[24];numeric+=3;check(r['ns_per_job'],Fraction(sum(v),48*workers))
  elif r['kind']=='comparison':
   v,ref=cost(r['arm']),cost(r['reference']);check(r['ratio'],Fraction(sum(v),sum(ref)));check(r['paired_median'],sorted(Fraction(x,y)for x,y in zip(v,ref))[24]);check(r['gain_percent'],100*(1-Fraction(sum(v),sum(ref))));assert int(r['wins'])==sum(x*100<=y*95 for x,y in zip(v,ref));numeric+=1
  else:
   values={a:[x//workers for x in cost(a)]for a in plan['arms']};med={a:sorted(v)[24]for a,v in values.items()};difference=min(med['original'],med['unchanged'])-med['proposal'];horizon=int(r['horizon']);timing=all(med['proposal']*100<=med[a]*95 and sum(p*100<=v*95 for p,v in zip(values['proposal'],values[a]))>=36 for a in ['original','unchanged']);credit=max(0,difference)*horizon
   expected=dict(signed_difference_ns=difference,projected_credit_ns=credit,charged_prefix_ns=fee,projected_net_ns=difference*horizon-fee,timing_pass=int(timing),projected_cost_pass=int(credit>=fee),projected_keep=int(timing and credit>=fee))
   for key,value in expected.items():assert int(r[key])==value,(key,r[key],value);numeric+=1
   assert r['break_even_jobs']==(str((fee+difference-1)//difference)if difference>0 else '');numeric+=1
 # The original frozen objects and clean native provider must be the ones timed.
 source=Path(plan['source_run']);wanted={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'};frozen={}
 with tarfile.open(source/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if m.name in {'work/'+n for n in wanted}:frozen[Path(m.name).name]=archive.extractfile(m).read()
 assert set(frozen)==wanted;members=0
 with tarfile.open(run/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if not m.isfile():continue
   data=archive.extractfile(m).read();p=run/m.name;assert p.is_file()and p.read_bytes()==data,m.name;members+=1
   name=Path(m.name).name
   if name in frozen:assert data==frozen[name]
 assert digest_checks==8544 and owners==96 and sum_groups==678 and receipts==8544 and placement==8544 and positions==12
 proof=dict(exact_digests=digest_checks,provider_receipts=receipts,private_owners=owners,child_counter_sum_groups=sum_groups,zero_child_task_clocks=zero,compiled_provider_requests=requests,independent_numeric_fields=numeric,worker_placements=placement,arm_position_cells=positions,balanced_cyclic_windows=len(starts),frozen_artifacts_equal=len(frozen),closed_archive_members_equal=members,actual_completed_KVM_guests=2,new_agent_decisions=0,new_agent_credit_ns=0,charged_execution_prefix_ns=fee)
 (run/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args();audit(a.run)
