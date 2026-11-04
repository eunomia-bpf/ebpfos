#!/usr/bin/env python3
"""Check every scenario from raw batches with independent integer arithmetic."""
import argparse,csv,gzip,io,json,math,tarfile
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def rows(p):return list(csv.DictReader(gzip.open(p,'rt')))
def audit(run):
 run=Path(run).absolute();plan=record(run/'plan.json.gz');data=rows(run/'decisions.csv.gz');assert len(data)==20
 assert plan['new_KVM_boots']==plan['new_agent_decisions']==plan['new_agent_credit_ns']==0,'forecast execution/credit classification changed'
 fee=0
 for index,source in enumerate(plan['charges']):
  saved=record(run/f'source-clock-{index}.json.gz');ns=int(saved['ns'])if'ns'in saved else int(Decimal(str(saved['seconds']))*10**9);assert ns==source['ns'];fee+=ns
 assert fee==plan['fee_ns'];integer_checks=0;gain_checks=0;signed_losses=0;target_rejections=0
 raw={copy:rows(run/f'source-batches-{copy}.csv.gz')for copy in [1,2]}
 for r in data:
  copy,workers,horizon=int(r['copy']),int(r['workers']),int(r['horizon']);groups=defaultdict(dict)
  for b in raw[copy]:
   if b['stage']=='timed'and b['size']=='67108864'and int(b['workers'])==workers:
    groups[b['arm']][int(b['block']),int(b['replay'])]=int(b['batch_ns'])//workers
  reference,proposal=groups['original'],groups['proposal'];assert len(reference)==len(proposal)==40 and reference.keys()==proposal.keys()
  original=sorted(reference.values())[20];candidate=sorted(proposal.values())[20];delta=original-candidate;credit=max(0,delta)*horizon;wins=sum(proposal[k]*100<=reference[k]*95 for k in reference);performance=int(candidate*100<=original*95 and wins>=30);covered=int(credit>=fee);control=int(len(groups.get('unchanged',{}))==40);net=delta*horizon-fee
  expected=dict(windows=40,minimum_wins=30,fee_ns=fee,original_upper_median_ns_per_job=original,proposal_upper_median_ns_per_job=candidate,signed_difference_ns_per_job=delta,original_only_credit_ns=credit,projected_net_ns=net,wins=wins,performance=performance,fee_covered=covered,unchanged_control_present=control,replay_keep=int(performance and covered and control))
  for key,value in expected.items():assert int(r[key])==value,(copy,workers,horizon,key);integer_checks+=1
  expected_break_even=str((fee+delta-1)//delta)if delta>0 else'';assert r['projected_prefix_break_even_jobs']==expected_break_even;integer_checks+=1
  gain=100*(1-Fraction(candidate,original));assert math.isclose(float(r['gain_percent']),float(gain),rel_tol=2e-12,abs_tol=1e-12);gain_checks+=1;signed_losses+=delta<0
  if workers in [8,16]and not covered:target_rejections+=1
  assert r['reason']==('observed-prefix-not-repaid'if not covered else'unchanged-control-unmeasured'if not control else'performance-rule-fails'if not performance else'replay-only;no-publication')
 members=0
 with tarfile.open(run/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if m.isfile():assert archive.extractfile(m).read()==(run/m.name).read_bytes();members+=1
 assert all(r['replay_keep']=='0'for r in data)
 proof=dict(independent_integer_fields=integer_checks,independent_Fraction_gains=gain_checks,target_budget_rejections=target_rejections,signed_regression_scenarios=signed_losses,source_batches=2*2066,source_clock_records=len(plan['charges']),observed_fee_ns=fee,closed_archive_members_equal=members,new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0)
 (run/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args();audit(a.run)
