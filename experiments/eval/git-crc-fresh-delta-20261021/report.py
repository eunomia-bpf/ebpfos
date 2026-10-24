#!/usr/bin/env python3
"""Preserve conditional decisions, exact future inputs, native costs and audit debt."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);spec=importlib.util.spec_from_file_location('fresh_delta_reader',HERE.parent/'git-crc-four-steps-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);intermediate=ROOT/'.build/wk-whole-kernel/fresh-delta-reader'/raw.name;reader.report(raw,intermediate);rows=table(raw/'report.csv.gz');state=record(raw/'state.json.gz');plan=record(raw/'proposal-plan.json.gz');decisions=[r for r in rows if r['kind']=='qualification_decision'];fixture=raw/'fixtures/fixture-uniform.json.gz';roles=[];compiled_requests=compiled_crc_calls=0
 if fixture.exists():
  facts=record(fixture);rows.append(dict(kind='reader_label_correction',inherited_transport_label='uniform',actual_future_distribution=facts['future_distribution'],scope='generic inherited reader labels describe the transport slot; actual future pack has28 deltas; timing values unchanged'));rows.extend(dict(kind='fresh_fixture',metric=key,value=value)for key,value in facts.items())
  for p in sorted((raw/'resident').glob('uniform-*/jobs.csv.gz')):
   if 'calibration'not in p.parent.name and'future'not in p.parent.name:continue
   expected=facts['expected_hash']if'future'in p.parent.name else facts['calibration_expected_hash'];jobs=table(p);compiled_requests+=sum(int(j['commands'])for j in jobs if j['compiled']=='1');compiled_crc_calls+=sum(int(j['calls'])for j in jobs if j['compiled']=='1')
   if not jobs or any(r['hash']!=expected or r['index_match']!='1'for r in jobs):raise ValueError('actual Git output differs from assigned pack')
   item=dict(kind='fixture_readback',guest=p.parent.name,expected_hash=expected,checked_jobs=len(jobs),selected_proposal_jobs=sum(r['role']=='selected'and r['phase']=='proposal'for r in jobs));selected=[j for j in jobs if j['role']=='selected'and j['phase']=='proposal'];item.update(compiled_requests=sum(int(j['commands'])for j in jobs if j['compiled']=='1'),compiled_CRC_API_calls=sum(int(j['calls'])for j in jobs if j['compiled']=='1'))
   if selected:item.update(selected_CRC_API_calls_per_job_min=min(int(j['calls'])for j in selected),selected_CRC_API_calls_per_job_max=max(int(j['calls'])for j in selected),selected_compiled_requests_per_job_min=min(int(j['commands'])for j in selected),selected_compiled_requests_per_job_max=max(int(j['commands'])for j in selected))
   roles.append(item);rows.append(item)
   if'future'in p.parent.name:
    copy=p.parent.name.rsplit('-',1)[1];cost=record(raw/'resident'/('uniform-'+copy)/'costs.json.gz');charge=cost['qualification_actual_ns']+cost['future_wall_ns']-sum(int(j['job_ns'])for j in jobs);indexed={(j['role'],int(j['block'])):int(j['job_ns'])for j in jobs if j['role']in ['reference','selected']};balance=-charge;last_negative=-1
    for index in range(8192):
     balance+=indexed['reference',index]-indexed['selected',index]
     if balance<0:last_negative=index+1
    rows.append(dict(kind='observed_reuse_recovery',copy=copy,observed_jobs=8192,charged_ns=charge,first_observed_prefix_with_all_later_balances_nonnegative=last_negative+1 if last_negative<8192 else'none_observed',final_balance_ns=balance,scope='full observed qualification and rollout overhead charged upfront; matched observed prefixes only; no horizon forecast'))
 if(raw/'fixture-object-size-correction.json.gz').exists():rows.append(dict(kind='fixture_metadata_correction',**record(raw/'fixture-object-size-correction.json.gz')))
 for prior in plan.get('prior_runs',[]):
  prior=Path(prior);stop=record(prior/'state.json.gz');rows.append(dict(kind='prior_preparation_stop',source=str(prior.relative_to(ROOT)),KVM_boots=stop['KVM_boots'],error=stop['error'],charged_ns=record(prior/'clock.json.gz')['ns']))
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
 prior_note=('Earlier preparation stopped before KVM because Git verify-pack requires the input.pack/input.idx basename pair; fixed before retry, and its elapsed cost is charged. '+''.join('Raw `'+str(Path(p).relative_to(ROOT))+'/`. 'for p in plan.get('prior_runs',[]))if plan.get('prior_runs')else'')
 future_roles=[r for r in roles if'future'in r['guest']and r['selected_proposal_jobs']]
 workload_note=(f'Selected future Git jobs issue {min(r["selected_CRC_API_calls_per_job_min"]for r in future_roles)}–{max(r["selected_CRC_API_calls_per_job_max"]for r in future_roles)} CRC calls and {min(r["selected_compiled_requests_per_job_min"]for r in future_roles)}–{max(r["selected_compiled_requests_per_job_max"]for r in future_roles)} compiled requests each; packed bytes, not reconstructed payload, determine this checksum work. 'if future_roles else'')
 text='Retained CRC transfer from uniform-pack qualification: '+outcome+(f'The preselected fresh pack contains {facts["distinct_objects"]} objects: four random bases/eight revisions each; {facts["delta_objects"]} deltas, {facts["source_bytes"]:,} reconstructed bytes and {facts["pack_bytes"]:,} packed bytes. 'if fixture.exists()else'')+workload_note+f'{state["KVM_boots"]} KVM attempts check {int(counts.get("checked_Git_jobs",0)):,} exact Git outputs/{counts.get("CRC_boundaries",0)} CRC boundaries. '+audit+f'Current fixture/preparation, qualification, selection and rollout overhead are charged; historical {plan["history_charge_ns"]/1e9:,.1f}s remains unpaid, and harness/reporting/billing remain unpriced. '+('A zero-KVM pack/index-basename stop is retained and charged. 'if plan.get('prior_runs')else'')+'No new source proposal or full agent payback claim. Generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`'+''.join(', prior `'+str(Path(p).relative_to(ROOT))+'/`'for p in plan.get('prior_runs',[]))+'.\n'
 if not state['complete']:text='Incomplete fresh delta-pack run: '+state.get('error',state['phase'])+f'. {state["KVM_boots"]} KVM attempts; no completed future credit. The pack/index basename is fixed before retry. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
