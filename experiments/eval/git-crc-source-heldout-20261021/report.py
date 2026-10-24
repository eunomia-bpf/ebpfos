#!/usr/bin/env python3
"""Read held-out future CRC jobs and preserve separate calibration/native ledgers."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');rows=[]
 if(raw/'resident/state.json.gz').exists():state['KVM_boots']=record(raw/'resident/state.json.gz')['KVM_boots']
 if(raw/'resident/state.json.gz').exists():
  spec=importlib.util.spec_from_file_location('source_heldout_resident_reader',HERE.parent/'git-crc-resident-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(raw/'resident',dest);rows=list(csv.DictReader(io.StringIO((dest/'results.csv').read_text())))
 for name,kind in [('scratch-controls/controls.json.gz','scratch_namespace_control'),('default-report-controls.json.gz','default_report_control'),('storage-runner-controls.json.gz','runner_host_control')]:
  if(raw/name).exists():rows.extend(dict(kind=kind,**item)for item in record(raw/name))
 plan=record(raw/'heldout-plan.json.gz');rows.extend(dict(kind='heldout_protocol',metric=k,value=v)for k,v in plan.items());decisions=[r for r in rows if r['kind']=='decision'];counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 for row in decisions:
  audit=int(row['future_audit_reference_ns'])+int(row['future_audit_native_ns']);rows.append(dict(kind='observed_audit_ledger',case=row['case'],copy=row['copy'],balance_after_observed_audits_ns=int(row['accounted_reuse_net_ns'])-audit,balance_after_audits_and_history_ns=int(row['history_net_of_actual_rollout_ns'])-audit,scope='all timed reference/native audit jobs added to the reuse ledger; no extrapolation'))
 fixture=raw/'fixtures/fixture-source.json.gz'
 if fixture.exists():rows.extend(dict(kind='heldout_fixture',metric=k,value=v)for k,v in record(fixture).items())
 if(raw/'fixtures/source-files.json.gz').exists():rows.extend(dict(kind='heldout_source_file',**item)for item in record(raw/'fixtures/source-files.json.gz'))
 # Every role in a given guest must check the exact pack assigned to that stage.
 fixture_roles=[]
 for p in sorted((raw/'resident').glob('source-*/jobs.csv.gz')):
  if'calibration'not in p.parent.name and'future'not in p.parent.name:continue
  expected=(record(fixture)['expected_hash']if'future'in p.parent.name else record(fixture)['calibration_expected_hash']);data=list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())));assert data and all(r['hash']==expected and r['index_match']=='1'for r in data)
  selected=sum(r['role']=='selected'and r['phase']=='proposal'for r in data);fixture_roles.append(dict(kind='fixture_readback',guest=p.parent.name,expected_hash=expected,checked_jobs=len(data),selected_proposal_jobs=selected));rows.append(fixture_roles[-1])
 span=lambda k,scale=1,fmt='.2f':format(min(float(r[k])for r in decisions)/scale,fmt)+'–'+format(max(float(r[k])for r in decisions)/scale,fmt)
 if decisions:outcome=f'The unchanged 5%/24-of32 timing rule passes {sum(int(r["performance"])for r in decisions)}/{len(decisions)}; the 8,192-job reuse rule keeps {sum(int(r["reuse_keep"])for r in decisions)}/{len(decisions)}. Credited future gains {span("credited_future_gain_percent")}%, realized savings {span("realized_savings_ns",1e9)}s, accounted reuse net {span("accounted_reuse_net_ns",1e9)}s; selected jobs cost {span("future_ratio_native",fmt=".3f")}x native Linux-source/{span("future_ratio_zlib",fmt=".3f")}x default zlib. '
 else:outcome='No completed price: '+state.get('error',state['phase'])+'. '
 text='The existing four-byte CRC proposal is calibrated on the first source-excerpt pack, then evaluated through unmodified Git index-pack on a preselected pack from 32 disjoint source files; each pack represents 2MiB before compression. '+outcome+f'{state["KVM_boots"]} KVM attempts check {counts.get("checked_Git_jobs",0)} exact pack/index jobs and {counts.get("CRC_boundaries",0)} CRC boundaries; actual proposal future jobs {sum(r["selected_proposal_jobs"]for r in fixture_roles)}. Current fixture construction, preparation, qualification, selection and rollout overhead are charged; timed reference/native audits have a separate ledger and prior source authoring stays unpaid. Harness creation, reporting and billing remain unpriced; full agent payback stays unestablished. Conditional future proposal execution follows the fixed cost rule; rejected proposals receive no future optimization credit. Shared host, generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
