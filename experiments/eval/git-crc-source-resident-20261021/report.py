#!/usr/bin/env python3
"""Read source-pack retention, actual rollout costs and the unchanged historical charge."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;spec=importlib.util.spec_from_file_location('source_resident_reader',HERE.parent/'git-crc-resident-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,dest)
 rows=list(csv.DictReader(io.StringIO((dest/'results.csv').read_text())));decisions=[r for r in rows if r['kind']=='decision'];plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 compiled_requests=0
 for copy in [1,2]:
  for stage in ['calibration','future']:
   path=raw/f'source-{stage}-{copy}/jobs.csv.gz'
   if not path.exists():continue
   with gzip.open(path,'rt')as stream:jobs=list(csv.DictReader(stream))
   for role,phase in sorted({(r['role'],r['phase'])for r in jobs}):
    group=[r for r in jobs if(r['role'],r['phase'])==(role,phase)];requests=sum(int(r['commands'])for r in group);compiled=int(group[0]['compiled']);compiled_requests+=requests*compiled
    rows.append(dict(kind='execution_work',case='source',copy=copy,stage=stage,role=role,phase=phase,compiled=compiled,jobs=len(group),zlib_API_calls=sum(int(r['calls'])for r in group),provider_requests=requests,provider_bytes=sum(int(r['bytes'])for r in group),scope='actual public API receipts; compiled requests invoke the linked provider through the test API; workload scale, not an isolated per-call price; default-zlib internals uninstrumented'))
 with gzip.open(raw/'prior-uniform.csv.gz','rt')as stream:prior=list(csv.DictReader(stream))
 for row in decisions:
  audit_ns=int(row['future_audit_reference_ns'])+int(row['future_audit_native_ns']);balance=int(row['accounted_reuse_net_ns'])-audit_ns
  rows.append(dict(kind='observed_audit_ledger',case='source',copy=row['copy'],timed_reference_audit_ns=row['future_audit_reference_ns'],timed_native_audit_ns=row['future_audit_native_ns'],balance_after_observed_audits_ns=balance,balance_after_audits_and_authoring_ns=balance-plan['historical_charge_ns'],scope='completed experiment accounting, charging all observed timed counterfactual and native audit jobs in addition to the reuse ledger; no extrapolation or new decision'))
  old=next(r for r in prior if r['kind']=='decision'and r['case']=='uniform'and r['copy']==row['copy'])
  for metric in ['reuse_keep','history_keep','original_wins','unchanged_wins','observed_future_gain_percent','accounted_reuse_net_ns','future_ratio_native','future_ratio_zlib']:
   rows.append(dict(kind='input_comparison',case='source',copy=row['copy'],metric=metric,value=row[metric],prior_value=old[metric],scope='same candidate, selector and horizon; different fixed pack and separate shared-host runs, no causal compiler claim'))
 rows.append(dict(kind='protocol',metric='selection_scope',value='existing proposal transferred to the preselected source pack; calibration and future jobs use this same pack; no new authoring or unseen-input claim'))
 rows.append(dict(kind='protocol',metric='prior_uniform_run',value=json.loads(gzip.decompress((raw/'comparison-context.json.gz').read_bytes()))['prior_uniform_run']))
 for key in ['scope','cases']:rows.append(dict(kind='protocol',metric=key,value=plan[key]))
 span=lambda key,scale=1,fmt='.2f':format(min(float(r[key])for r in decisions)/scale,fmt)+'–'+format(max(float(r[key])for r in decisions)/scale,fmt)
 if decisions:
  outcome=f'The fixed 5%/24-of32 timing rule passes {sum(int(r["performance"])for r in decisions)}/{len(decisions)}; the cost rule retains {sum(int(r["reuse_keep"])for r in decisions)}/{len(decisions)} (projected credit {span("projected_credit_ns",1e9)}s, fee {span("decision_reuse_fee_ns",1e9)}s). Credited job gains {span("credited_future_gain_percent")}%, accounted reuse net {span("accounted_reuse_net_ns",1e9)}s. Retained jobs cost {span("future_ratio_native",fmt=".3f")}x native-source/{span("future_ratio_zlib",fmt=".3f")}x native-zlib; rejected versions receive zero credit. '
 else:outcome='No complete decision; '+json.loads(gzip.decompress((raw/'state.json.gz').read_bytes())).get('error','incomplete')+'. '
 text=('Existing linked CRC proposal through unmodified Git index-pack on the preselected Linux-source pack: two order-reversed copies, 8,192-job horizon. '+outcome+f'{counts["KVM_boots"]} KVM guests pass {int(counts["checked_Git_jobs"]):,} exact pack/index checks and {counts["CRC_boundaries"]} CRC boundaries over {compiled_requests:,} compiled provider requests. Current preparation, qualification, selection and rollout overhead are charged; periodic native and timed reference audits have a separate ledger. Carried authoring charge {plan["historical_charge_ns"]/1e9:,.1f}s; its rule keeps {counts["history_keeps"]}/{counts["decisions"]}. Same calibration/future pack, no new proposal or compiler change. Earlier trials, harness work, reporting and billing stay unpriced; full agent payback unestablished. Shared host; generic extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n')
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;assert len(text.strip().splitlines())==1;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-source-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
