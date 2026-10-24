#!/usr/bin/env python3
"""Report one observed agent decision and fully charged bounded future."""
import argparse,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def payload(rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()
def report(raw,dest=None):
 dest=dest or HERE;dest.mkdir(parents=True,exist_ok=True);assert record(raw/'state.json.gz')['complete'];decision=table(raw/'copy-1-agent/decision.csv.gz')[0];keep=int(decision['keep_reuse']);p=record(raw/'preparation.json.gz');rows=[dict(kind='decision',**decision)];guests={};production={}
 for mode in ['control','agent']:
  guests[mode]=record(raw/('copy-1-'+mode+'-elapsed.json.gz'))['ns'];b=table(raw/f'copy-1-{mode}/batches.csv.gz');prod=[int(x['batch_ns'])for x in b if x['role']=='selected'];assert len(prod)==512;production[mode]=sum(prod);rows.append(dict(kind='production',mode=mode,version=3 if mode=='agent'and keep else 1,jobs=16384,batches=512,total_ns=sum(prod),mean_ns_per_job=sum(prod)/16384,median_batch_ns=statistics.median(prod),p05_batch_ns=sorted(prod)[25],p95_batch_ns=sorted(prod)[486]));rows.append(dict(kind='guest',mode=mode,total_ns=guests[mode]))
 for phase in ['base','unchanged','proposal']:
  v=[int(x['job_ns'])for x in table(raw/'copy-1-agent/batches.csv.gz')if x['role']=='calibration'and x['phase']==phase];rows.append(dict(kind='qualification',phase=phase,blocks=8,upper_median_job_ns=sorted(v)[4],minimum_job_ns=min(v),maximum_job_ns=max(v)))
 final=(raw/'supervisor-exit.json.gz').exists()and(raw/'initial-readback-clock.json.gz').exists();cost={}
 if final:
  prior=record(raw/'prior-failed-study.json.gz')['ns']if(raw/'prior-failed-study.json.gz').exists()else 0;closed=prior+record(raw/'supervisor-exit.json.gz')['elapsed_ns']+record(raw/'initial-readback-clock.json.gz')['ns'];remainder=closed-p['shared_ns']-p['agent_extra_ns']-sum(guests.values());assert remainder>=0;cost=dict(prior_failed_study_ns=prior,shared_preparation_ns=p['shared_ns'],agent_extra_preparation_ns=p['agent_extra_ns'],control_guest_ns=guests['control'],agent_guest_ns=guests['agent'],closed_study_ns=closed,failed_setup_and_observer_remainder_ns=remainder,standalone_control_ns=p['shared_ns']+guests['control'],standalone_agent_ns=p['shared_ns']+p['agent_extra_ns']+guests['agent']+remainder,standalone_control_minus_agent_ns=guests['control']-p['agent_extra_ns']-guests['agent']-remainder,study_one_future_reference_ns=p['shared_ns']+guests['control'],study_one_future_balance_ns=p['shared_ns']+guests['control']-closed,production_control_minus_agent_ns=production['control']-production['agent'],new_savings_credit_ns=0)
  rows.extend(dict(kind='cost',metric=k,value=v)for k,v in cost.items())
 comparisons=[]
 if final:
  native=table(raw/'native-reference/report.csv.gz')
  for mode in ['agent','control']:
   algorithm='native-candidate'if mode=='agent'and keep else'native-original'
   for n in native:
    if n['kind']!='comparison'or n['compiled_mode']!='agent'or n['algorithm']!=algorithm:continue
    native_ns=int(n['native_standalone_ns']);compiled_ns=cost['standalone_'+mode+'_ns'];value=dict(kind='native_reference',mode=mode,copy=int(n['copy']),algorithm=algorithm,algorithm_matched=1,compiled_standalone_ns=compiled_ns,native_standalone_ns=native_ns,full_ratio=compiled_ns/native_ns,full_excess_ns=compiled_ns-native_ns);rows.append(value);comparisons.append(value)
 prior=table(raw/'previous-pair-report.csv.gz');rows.extend({**x,'kind':'previous_'+x['kind']}for x in prior);summary={}
 if final:
  oldcost={x['metric']:int(x['value'])for x in prior if x['kind']=='cost'};oldkeep=int(next(x for x in prior if x['kind']=='decision')['keep_reuse']);summary=dict(kind='two_pairs',retained_pairs=oldkeep+keep,completed_guests=4,future_jobs_each=16384,minimum_standalone_saving_ns=min(oldcost['standalone_control_minus_agent_ns'],cost['standalone_control_minus_agent_ns']),maximum_standalone_saving_ns=max(oldcost['standalone_control_minus_agent_ns'],cost['standalone_control_minus_agent_ns']),two_study_balance_ns=oldcost['study_one_future_balance_ns']+cost['study_one_future_balance_ns']);rows.append(summary)
 proof=record(raw/'independent-controls.json.gz');rows.extend(dict(kind='count',metric=k,value=v)for k,v in proof.items());charged=f"{cost['standalone_control_minus_agent_ns']/1e9:+.3f} s"if final else'pending closed readback';study=f"{cost['study_one_future_balance_ns']/1e9:+.3f} s"if final else'pending'
 ratios=[float(x['full_ratio'])for x in rows if x['kind']in ['native_reference','previous_native_reference']and x['mode']=='agent'];reference=f"{min(ratios):.3f}–{max(ratios):.3f}×"if ratios else'pending';benefit=f"{summary['minimum_standalone_saving_ns']/1e9:+.3f}–{summary['maximum_standalone_saving_ns']/1e9:+.3f} s"if summary else'pending';total=f"{summary['two_study_balance_ns']/1e9:+.3f} s"if summary else'pending'
 text=(f"Two fresh eight-vCPU KVM guests repeat the fixed 32-caller,16,384-job future with control first and reversed allocation,worker launch and calibration arm orders. The eight-block C++ controller and six-win,5%-gain selector match the first pair byte for byte; the rollout allowance is unchanged. New selection records performance={decision['performance']}, credit {int(decision['credit_ns'])/1e9:.3f} s and fee {int(decision['reuse_fee_used_ns'])/1e9:.3f} s: {'keep'if keep else'decline'}, publishing to {32*keep} exercised owners. Across both orders, {summary.get('retained_pairs','pending')}/2 keep and charged standalone savings against compiled controls span {benefit}. Both studies against two unchanged futures balance {total}. Full-agent cost against retained matched native futures spans {reference}. Native runs precede these pairs,add child CPU counters and conservatively charge nonadditive archive/readback costs; ratios are descriptive. All {proof['checked_Git_outputs']:,} fresh Git outputs and {proof['CRC_boundaries']:,} boundaries match. Seven component inputs,eleven application files and six fixtures match retained evidence. Previously measured inputs,two sequential pairs,no isolated policy/order effect or lifetime-profit claim; partial history and later analyst work excluded. No new candidate,call price or whole-kernel result. Generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `results/{raw.name}/`, first pair `results/wk-git-crc-agent8-20261023-01/`.\n")
 if(raw/'inactive-build-tool-relocation.json.gz').exists():text=text.rstrip()+' Inactive build tools moved byte intact to external scratch;canonical inputs stayed fixed.\n'
 data=payload(rows);assert len(data)<1_000_000;(dest/'results.csv').write_bytes(data);(dest/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress(data));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
