#!/usr/bin/env python3
"""Preserve conditional decisions, exact future inputs, native costs and audit debt."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);spec=importlib.util.spec_from_file_location('fresh_reuse_reader',HERE.parent/'git-crc-four-steps-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);intermediate=ROOT/'.build/wk-whole-kernel/fresh-reuse-reader'/raw.name;reader.report(raw,intermediate);rows=table(raw/'report.csv.gz');state=record(raw/'state.json.gz');plan=record(raw/'proposal-plan.json.gz');decisions=[r for r in rows if r['kind']=='qualification_decision'];fixture=raw/'fixtures/fixture-uniform.json.gz';roles=[];compiled_requests=compiled_crc_calls=0
 if fixture.exists():
  facts=record(fixture);rows.extend(dict(kind='fresh_fixture',metric=key,value=value)for key,value in facts.items())
  for p in sorted((raw/'resident').glob('uniform-*/jobs.csv.gz')):
   if 'calibration'not in p.parent.name and'future'not in p.parent.name:continue
   expected=facts['expected_hash']if'future'in p.parent.name else facts['calibration_expected_hash'];jobs=table(p);compiled_requests+=sum(int(j['commands'])for j in jobs if j['compiled']=='1');compiled_crc_calls+=sum(int(j['calls'])for j in jobs if j['compiled']=='1')
   if not jobs or any(r['hash']!=expected or r['index_match']!='1'for r in jobs):raise ValueError('actual Git output differs from assigned pack')
   item=dict(kind='fixture_readback',guest=p.parent.name,expected_hash=expected,checked_jobs=len(jobs),selected_proposal_jobs=sum(r['role']=='selected'and r['phase']=='proposal'for r in jobs));roles.append(item);rows.append(item)
   if'future'in p.parent.name:
    copy=p.parent.name.rsplit('-',1)[1];cost=record(raw/'resident'/('uniform-'+copy)/'costs.json.gz');charge=cost['qualification_actual_ns']+cost['future_wall_ns']-sum(int(j['job_ns'])for j in jobs);indexed={(j['role'],int(j['block'])):int(j['job_ns'])for j in jobs if j['role']in ['reference','selected']};balance=-charge;last_negative=-1
    for index in range(8192):
     balance+=indexed['reference',index]-indexed['selected',index]
     if balance<0:last_negative=index+1
    rows.append(dict(kind='observed_reuse_recovery',copy=copy,observed_jobs=8192,charged_ns=charge,first_observed_prefix_with_all_later_balances_nonnegative=last_negative+1 if last_negative<8192 else'none_observed',final_balance_ns=balance,scope='full observed qualification and rollout overhead charged upfront; matched observed prefixes only; no horizon forecast'))
 if(raw/'fixture-cost.json.gz').exists():rows.append(dict(kind='fixture_construction_cost',**record(raw/'fixture-cost.json.gz')))
 for key,value in dict(compiled_requests=compiled_requests,compiled_CRC_API_calls=compiled_crc_calls).items():rows.append(dict(kind='fresh_workload_count',metric=key,value=value))
 counts={r['metric']:r['value']for r in rows if r['kind']=='proposal_count'}
 def span(key,scale=1,fmt='.2f',population=None):
  values=[float(r[key])/scale for r in(population if population is not None else decisions)];return format(min(values),fmt)+'–'+format(max(values),fmt)
 if state['complete']:
  kept=[r for r in decisions if r['reuse_keep']=='1'];outcome=f'Timing passes {sum(int(r["performance"])for r in decisions)}/2 and cost keeps {len(kept)}/2 under the unchanged 5%/24-of32 and 8,192-job rules. Realized savings {span("realized_savings_ns",1e9)}s; bounded reuse net {span("accounted_reuse_net_ns",1e9)}s. '
  if kept:outcome+=f'Selected future jobs cost {span("future_ratio_native",fmt=".3f",population=kept)}x native Linux-source/{span("future_ratio_zlib",fmt=".3f",population=kept)}x zlib. '
 else:outcome='Incomplete run: '+state.get('error',state['phase'])+'. '
 audits=[r for r in rows if r['kind']=='observed_audit_ledger'];audit=(f'Including observed future audits, net is {span("balance_after_observed_audits_ns",1e9,population=audits)}s. 'if audits else'')
 text='The retained four-byte CRC component is qualified on the existing uniform pack, then conditionally used through unmodified Git index-pack on a fresh pack of 32 objects and 2 MiB fixed before qualification. '+outcome+f'{state["KVM_boots"]} KVM attempts check {counts.get("checked_Git_jobs",0)} exact Git outputs/{counts.get("CRC_boundaries",0)} CRC boundaries and {compiled_requests:,} compiled requests; actual proposal future jobs {sum(r["selected_proposal_jobs"]for r in roles)}. Identical compiled/native inputs are reused; fixture construction, preparation, qualification, selection and rollout overhead are charged. '+audit+f'Historical {plan["history_charge_ns"]/1e9:,.1f}s remains unpaid; earlier planning/harness creation, reporting and billing remain unpriced. No new source proposal or full agent payback claim. Shared host, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
