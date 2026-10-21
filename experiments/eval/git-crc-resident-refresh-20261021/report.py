#!/usr/bin/env python3
"""Report actual retained choices, measured reuse costs and carried history."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;spec=importlib.util.spec_from_file_location('resident_refresh_base',HERE.parent/'git-crc-resident-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,dest)
 with(dest/'results.csv').open()as stream:rows=list(csv.DictReader(stream))
 with gzip.open(raw/'prior-resident.csv.gz','rt')as stream:prior=list(csv.DictReader(stream))
 rows.extend(dict(row,kind='prior_'+row['kind'])for row in prior if row['kind']in['compiler','image'])
 metrics=['reuse_keep','history_keep','gain_percent','accounted_reuse_net_ns','credited_future_gain_percent','future_ratio_native','future_ratio_zlib','qualification_actual_ns','future_overhead_ns']
 for row in list(rows):
  if row['kind']!='decision':continue
  previous=next(old for old in prior if old['kind']=='decision'and old['case']==row['case']and old['copy']==row['copy'])
  for metric in metrics:rows.append(dict(kind='snapshot_comparison',case=row['case'],copy=row['copy'],metric=metric,value=row[metric],prior_value=previous[metric],scope='same fixed selection rule and8192-job horizon; refreshed compiled bytes and shared-host runs, no isolated compiler attribution'))
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));thresholds=[];audit_balances=[]
 for decision in [r for r in rows if r['kind']=='decision']:
  case,copy=decision['case'],decision['copy'];horizon=plan['future_jobs'];keep=int(decision['reuse_keep'])
  with gzip.open(raw/f'{case}-future-{copy}/jobs.csv.gz','rt')as stream:jobs=list(csv.DictReader(stream))
  cost=json.loads(gzip.decompress((raw/f'{case}-{copy}/costs.json.gz').read_bytes()));overhead=cost['future_wall_ns']-sum(int(r['job_ns'])for r in jobs);fee=cost['qualification_actual_ns']+overhead;by_role={role:{int(r['block']):int(r['job_ns'])for r in jobs if r['role']==role}for role in ['reference','selected']};savings=[0];references=[0]
  for block in range(horizon):
   a,b=by_role['reference'][block],by_role['selected'][block];savings.append(savings[-1]+(a-b if keep else 0));references.append(references[-1]+a)
  balances=[value-fee for value in savings];last_nonpositive=max((i for i,value in enumerate(balances)if value<=0),default=-1);positive_from=last_nonpositive+1 if last_nonpositive<horizon else''
  assert balances[-1]==int(decision['accounted_reuse_net_ns'])and savings[-1]==int(decision['realized_savings_ns'])
  points=sorted(set(range(0,horizon+1,512))|{horizon}|({positive_from-1,positive_from}if positive_from!=''else set()))
  for n in points:
   native=sum(int(r['job_ns'])for r in jobs if r['role']=='oracle'and int(r['block'])<n);after_audits=balances[n]-references[n]-native
   rows.append(dict(kind='prefix_ledger',case=case,copy=copy,jobs=n,credited_savings_ns=savings[n],qualification_ns=cost['qualification_actual_ns'],full_rollout_overhead_ns=overhead,reuse_balance_ns=balances[n],carried_authoring_ns=plan['historical_charge_ns'],balance_after_authoring_ns=balances[n]-plan['historical_charge_ns'],timed_reference_audit_ns=references[n],timed_native_audit_ns=native,balance_after_observed_audits_ns=after_audits,scope='post-hoc completed-run accounting; full8192-job rollout overhead charged even at short prefixes; no extrapolation or new retention decision'))
   if n==horizon:audit_balances.append(after_audits)
  rows.append(dict(kind='prefix_summary',case=case,copy=copy,positive_through8192_from_jobs=positive_from,final_reuse_balance_ns=balances[-1],final_balance_after_authoring_ns=balances[-1]-plan['historical_charge_ns']))
  thresholds.append(positive_from)
 rows.append(dict(kind='protocol',metric='new_candidate_creation',value=0,scope='pre-existing agent proposal; original historical charge is retained, not reset'))
 text=(dest/'analysis.md').read_text().replace('Same candidate bytes, 5%/24-of32 two-control rule and 8,192-job horizon;', 'Refreshed compiled components from the same original CRC source and pre-existing proposal; unchanged 5%/24-of32 two-control rule and 8,192-job horizon;').replace('no whole-kernel benefit claim.', 'no whole-kernel benefit claim or isolated compiler attribution; prior/current decisions and native prices remain in the CSV.')
 state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()))
 if not state['complete']:text=text.rstrip()+' Replay stopped: '+state.get('error',state['phase'])+'.\n'
 if thresholds:
  positive=[n for n in thresholds if n!=''];crossing=f'reuse balances stay positive from {min(positive):,}–{max(positive):,} jobs through8,192 in {len(positive)}/{len(thresholds)} copies'if positive else'no observed prefix covers reuse costs'
  text=text.replace(' [CSV](results.csv);',f' Charging the full measured rollout overhead at every prefix, {crossing}; adding timed reference/native audit jobs leaves {min(audit_balances)/1e9:+.2f}–{max(audit_balances)/1e9:+.2f}s at the endpoint. These are recorded prefixes, with no extrapolation or new decision. [CSV](results.csv);')
 if state['complete']:
  decisions=[r for r in rows if r['kind']=='decision'];counts={r['metric']:r['value']for r in rows if r['kind']=='count'};gains=[float(r['credited_future_gain_percent'])for r in decisions];nets=[float(r['accounted_reuse_net_ns'])/1e9 for r in decisions];native=[float(r['future_ratio_native'])for r in decisions];zlib=[float(r['future_ratio_zlib'])for r in decisions]
  text=f'Four KVM guests repeat the fixed 5%/24-of32 selection rule and 8,192-job horizon on the warmed uniform2MiB Git pack: reuse keeps {counts["reuse_keeps"]}/2, selected jobs save {min(gains):.2f}–{max(gains):.2f}% and cost {min(native):.3f}–{max(native):.3f}x native-source/{min(zlib):.3f}–{max(zlib):.3f}x native-zlib. All {int(counts["checked_Git_jobs"]):,} pack/index checks and {counts["CRC_boundaries"]} CRC boundaries match. Charging measured preparation, qualification, selection and rollout overhead leaves {min(nets):+.2f}–{max(nets):+.2f}s; {crossing}. Adding timed reference/native audit jobs instead leaves {min(audit_balances)/1e9:+.2f}–{max(audit_balances)/1e9:+.2f}s. The carried {plan["historical_charge_ns"]/1e9:,.1f}s authoring charge remains unpaid; its rule keeps {counts["history_keeps"]}/2. This reuses the existing agent proposal and original CRC source through a public-zlib userspace fixture. Earlier research, harness construction, reporting and billing remain unpriced; full agent payback is unestablished. Shared host, generic verifier extensions/cap2,048 versus upstream256; no isolated compiler attribution or whole-kernel benefit claim. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000 and len(text.strip().splitlines())==1;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-refresh-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
