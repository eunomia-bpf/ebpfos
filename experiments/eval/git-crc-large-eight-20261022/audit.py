#!/usr/bin/env python3
"""Read back actual CRC qualification, future costs and native ratios independently."""
import argparse,collections,csv,gzip,json,math,tarfile
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def median(v):
 s=sorted(v);return (s[(len(s)-1)//2]+s[len(s)//2])/2
def audit(raw,report=None):
 state=record(raw/'state.json.gz');assert state['complete'];child=raw/'resident';plan=record(child/'plan.json.gz');facts=record(raw/'fixtures/pack-fixtures.json.gz')['uniform'];assert facts['source_bytes']==16777216 and facts['distinct_objects']==32
 with (report or HERE/'results.csv').open()as f:published=list(csv.DictReader(f))
 decisions={int(r['copy']):r for r in published if r['kind']=='qualification_decision'}
 numeric=checked=boundaries=owner_count=compiled_requests=keeps=0
 controls=[]
 for copy in [1,2]:
  d=decisions[copy];episode=child/f'uniform-large-{copy}';cost=record(episode/'costs.json.gz');cal=child/f'uniform-large-calibration-{copy}'
  calibration=table(cal/'batches.csv.gz');idx={(r['role'],r['phase'],int(r['block'])):int(r['batch_ns'])for r in calibration};assert len(idx)==160
  prices={phase:sorted(idx['calibration',phase,b]//8 for b in range(32))[16]for phase in ['base','unchanged','proposal']}
  wins=[sum(100*(idx['calibration','proposal',b]//8)<=95*(idx['calibration',phase,b]//8)for b in range(32))for phase in ['base','unchanged']]
  performance=int(100*prices['proposal']<=95*min(prices['base'],prices['unchanged'])and min(wins)>=24)
  credit=8192*max(0,min(prices['base'],prices['unchanged'])-prices['proposal']);keep=int(performance and credit>=int(d['decision_reuse_fee_ns']));keeps+=keep
  expected=dict(performance=performance,reuse_keep=keep,original_wins=wins[0],unchanged_wins=wins[1],original_median_ns_per_job=prices['base'],unchanged_median_ns_per_job=prices['unchanged'],proposal_median_ns_per_job=prices['proposal'],projected_credit_ns=credit,qualification_actual_ns=sum(cost[k]for k in ['shared_preparation_ns','calibration_wall_ns','decision_wall_ns']))
  future=child/f'uniform-large-future-{copy}';sessions=[('calibration',cal)]
  saving=overhead=0
  if keep:
   sessions.append(('future',future));timings=table(future/'batches.csv.gz');paired={(r['role'],int(r['block'])):int(r['batch_ns'])for r in timings if r['role']in ['reference','selected']};oracle={(r['phase'],int(r['block'])):int(r['batch_ns'])for r in timings if r['role']=='oracle'};assert len(paired)==2048 and len(oracle)==128
   saving=sum(paired['reference',b]-paired['selected',b]for b in range(1024));overhead=cost['future_wall_ns']-sum(int(r['batch_ns'])for r in timings);assert overhead>=0
   for key,phase in [('future_ratio_native','base'),('future_ratio_zlib','builtin')]:
    value=median([Fraction(paired['selected',b],oracle[phase,b])for b in range(0,1024,16)]);assert math.isclose(float(d[key]),float(value),rel_tol=1e-12);numeric+=1
   audit_ns=sum(paired['reference',b]for b in range(1024))+sum(oracle.values());ledger=next(r for r in published if r['kind']=='observed_audit_ledger'and int(r['copy'])==copy);net=saving-expected['qualification_actual_ns']-overhead
   for key,value in dict(audit_job_ns=audit_ns,balance_after_observed_audits_ns=net-audit_ns,balance_after_audits_and_history_ns=net-audit_ns-plan['historical_charge_ns']).items():assert int(ledger[key])==value;numeric+=1
  else:assert not future.exists()and cost['future_skipped']and cost['future_wall_ns']==0
  expected.update(realized_savings_ns=saving,future_overhead_ns=overhead,accounted_reuse_net_ns=saving-expected['qualification_actual_ns']-overhead,future_selected_jobs=8192*keep,future_selected_batches=1024*keep)
  for key,value in expected.items():assert int(d[key])==value,(copy,key);numeric+=1
  for phase in ['base','unchanged','proposal']:
   for native,label in [('base','native-source'),('builtin','native-zlib')]:
    value=median([Fraction(idx['calibration',phase,b],idx['oracle',native,b])for b in range(32)]);row=next(r for r in published if r['kind']=='calibration_native_ratio'and int(r['copy'])==copy and r['arm']==phase and r['native']==label);assert math.isclose(float(row['ratio']),float(value),rel_tol=1e-12);numeric+=1
  for stage,guest in sessions:
   jobs=table(guest/'jobs.csv.gz');timings=table(guest/'batches.csv.gz');owners=table(guest/'owners.csv.gz');assert table(guest/'clock.csv.gz')==[dict(start='hpet',end='hpet')];assert table(guest/'capacity.csv.gz')==[dict(online_cpus='8',callers='8')]
   assert len(jobs)==(1280 if stage=='calibration'else 17408)and len(timings)==(160 if stage=='calibration'else 2176)
   phases=['base','unchanged','proposal']if stage=='calibration'else['base','proposal'];assert {(r['worker'],r['phase'],r['cpu'])for r in owners}=={(str(w),p,str(w))for w in range(8)for p in phases};assert len({r['map_id']for r in owners})==len(owners);owner_count+=len(owners)
   for owner in owners:
    cells=table(guest/('checks-'+owner['phase']+'-'+owner['worker']+'.csv.gz'));assert len(cells)==(40 if owner['phase']=='base'else 80);assert all(r['expected']==r['result']for r in cells);boundaries+=len(cells)
   groups=collections.defaultdict(list)
   for j in jobs:
    assert j['pack']=='uniform'and j['hash']==facts['expected_hash']and int(j['index_bytes'])==facts['index_bytes']and j['index_match']=='1'
    assert int(j['compiled'])==int(j['role']!='oracle');assert int(j['version'])=={'base':1,'builtin':1,'unchanged':2,'proposal':3}[j['phase']]
    groups[j['role'],j['phase'],j['block']].append(j);compiled_requests+=int(j['compiled'])*int(j['commands'])
   for b in timings:
    group=groups[b['role'],b['phase'],b['block']];assert len(group)==8 and {r['worker']for r in group}==set(map(str,range(8)));assert int(b['jobs'])==8 and int(b['job_ns'])==int(b['batch_ns'])//8
   checked+=len(jobs)
   controls.append(dict(copy=copy,stage=stage,jobs=len(jobs),timed_batches=len(timings),private_owners=len(owners)))
 assert state['KVM_boots']==2+keeps and checked==2560+17408*keeps and boundaries==3200+960*keeps
 proofs=[]
 for archive in sorted(raw.rglob('work.tar.gz')):
  count=size=0
  with tarfile.open(archive,'r|gz')as stream:
   for member in stream:
    if member.isfile():
     assert stream.extractfile(member).read()==(archive.parent/member.name).read_bytes(),member.name;count+=1;size+=member.size
  proofs.append(dict(archive=str(archive.relative_to(raw)),files=count,bytes=size,byte_equal=True))
 assert len(proofs)==2
 counts={r['metric']:int(r['value'])for r in published if r['kind']=='proposal_count'};assert counts==dict(actual_KVM_attempts=state['KVM_boots'],checked_Git_jobs=checked,CRC_boundaries=boundaries,private_owners=owner_count,compiled_requests=compiled_requests,proposal_calibration_jobs=512,proposal_future_jobs=8192*keeps)
 result=dict(actual_KVM_attempts=state['KVM_boots'],cost_keeps=keeps,checked_Git_jobs=checked,CRC_boundary_outputs=boundaries,private_owners=owner_count,compiled_requests=compiled_requests,independent_numeric_fields=numeric,work_archives_byte_equal=len(proofs),source_bytes=16777216,new_KVM_boots_by_audit=0,sessions=controls)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));(raw/'archive-readback.json.gz').write_bytes(gzip.compress(json.dumps(proofs).encode()));print(json.dumps(result))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
