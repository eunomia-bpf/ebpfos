#!/usr/bin/env python3
"""Read delta-rich Git application timings, fixed decisions and separate cost ledgers."""
import argparse,collections,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');rows=[]
 if(raw/'resident/state.json.gz').exists():state['KVM_boots']=record(raw/'resident/state.json.gz')['KVM_boots']
 if(raw/'resident/state.json.gz').exists():
  spec=importlib.util.spec_from_file_location('source_heldout_resident_reader',HERE.parent/'git-crc-resident-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(raw/'resident',dest);rows=list(csv.DictReader(io.StringIO((dest/'results.csv').read_text())))
 plan=record(raw/'heldout-plan.json.gz');rows.extend(dict(kind='heldout_protocol',metric=k,value=v)for k,v in plan.items());decisions=[r for r in rows if r['kind']=='decision'];counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 for row in decisions:
  audit=int(row['future_audit_reference_ns'])+int(row['future_audit_native_ns']);rows.append(dict(kind='observed_audit_ledger',case=row['case'],copy=row['copy'],balance_after_observed_audits_ns=int(row['accounted_reuse_net_ns'])-audit,balance_after_audits_and_history_ns=int(row['history_net_of_actual_rollout_ns'])-audit,scope='all timed reference/native audit jobs added to the reuse ledger; no extrapolation'))
 delta_fixtures=[]
 for stage in ['calibration','future']:
  fixture=raw/stage/'fixture-source.json.gz'
  if fixture.exists():
   metadata=record(fixture);delta_fixtures.append(metadata);rows.extend(dict(kind='delta_fixture',stage=stage,metric=k,value=v)for k,v in metadata.items())
 if(raw/'fixtures/source-files.json.gz').exists():rows.extend(dict(kind='heldout_source_file',**item)for item in record(raw/'fixtures/source-files.json.gz'))
 # Every role in a given guest must check the exact pack assigned to that stage.
 fixture_roles=[]
 for p in sorted((raw/'resident').glob('source-*/jobs.csv.gz')):
  if'calibration'not in p.parent.name and'future'not in p.parent.name:continue
  expected=record(raw/('future'if'future'in p.parent.name else'calibration')/'fixture-source.json.gz')['expected_hash'];data=list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())));assert data and all(r['hash']==expected and r['index_match']=='1'for r in data)
  groups=collections.defaultdict(list)
  for entry in data:
   if entry['phase']!='builtin':groups[entry['role'],entry['phase']].append(entry)
  for(role,phase),group in sorted(groups.items()):
   rows.append(dict(kind='CRC_execution',guest=p.parent.name,role=role,phase=phase,jobs=len(group),compiled=group[0]['compiled'],min_CRC_calls=min(int(e['calls'])for e in group),max_CRC_calls=max(int(e['calls'])for e in group),min_CRC_bytes=min(int(e['bytes'])for e in group),max_CRC_bytes=max(int(e['bytes'])for e in group),min_chunk_commands=min(int(e['commands'])for e in group),max_chunk_commands=max(int(e['commands'])for e in group),total_chunk_commands=sum(int(e['commands'])for e in group),actual_BPF_test_requests=sum(int(e['commands'])for e in group if e['compiled']=='1')))
  selected=sum(r['role']=='selected'and r['phase']=='proposal'for r in data);fixture_roles.append(dict(kind='fixture_readback',guest=p.parent.name,expected_hash=expected,checked_jobs=len(data),selected_proposal_jobs=selected));rows.append(fixture_roles[-1])
 commands=sum(int(r['actual_BPF_test_requests'])for r in rows if r['kind']=='CRC_execution');rows.append(dict(kind='count',metric='Git_BPF_test_requests',value=commands,scope='Git jobs only; separate CRC boundary checks excluded'))
 span=lambda k,scale=1,fmt='.2f':format(min(float(r[k])for r in decisions)/scale,fmt)+'–'+format(max(float(r[k])for r in decisions)/scale,fmt)
 if decisions:outcome=f'The unchanged 5%/24-of32 timing rule passes {sum(int(r["performance"])for r in decisions)}/{len(decisions)}; the 8,192-job reuse rule keeps {sum(int(r["reuse_keep"])for r in decisions)}/{len(decisions)}. Credited future gains {span("credited_future_gain_percent")}%, realized savings {span("realized_savings_ns",1e9)}s, accounted reuse net {span("accounted_reuse_net_ns",1e9)}s; selected jobs cost {span("future_ratio_native",fmt=".3f")}x native Linux-source/{span("future_ratio_zlib",fmt=".3f")}x default zlib. '
 else:outcome='No completed price: '+state.get('error',state['phase'])+'. '
 delta_summary=(f" Each contains {delta_fixtures[0]['delta_objects']} deltas and four full objects at maximum depth {max(f['max_delta_depth']for f in delta_fixtures)}; compressed sizes are {delta_fixtures[0]['pack_bytes']:,}/{delta_fixtures[1]['pack_bytes']:,} bytes."if len(delta_fixtures)==2 else'')
 receipt_groups=[r for r in rows if r['kind']=='CRC_execution'and'future'in r['guest']and r['role']=='selected']
 receipt_summary=(' Future jobs issue '+str(receipt_groups[0]['min_chunk_commands'])+' commands over '+str(receipt_groups[0]['min_CRC_bytes'])+' CRC bytes each.'if receipt_groups and all(r['min_chunk_commands']==r['max_chunk_commands']==receipt_groups[0]['min_chunk_commands']and r['min_CRC_bytes']==r['max_CRC_bytes']==receipt_groups[0]['min_CRC_bytes']for r in receipt_groups)else'')
 text='Unmodified Git index-pack tests the existing linked four-byte CRC proposal on disjoint calibration/future packs, each with 32 related 64 KiB source-excerpt revisions.'+delta_summary+' '+outcome+f'{state["KVM_boots"]} KVM attempts check {counts.get("checked_Git_jobs",0)} exact pack/index jobs, {counts.get("CRC_boundaries",0)} CRC boundaries and {commands:,} Git-issued BPF requests; actual proposal future jobs {sum(r["selected_proposal_jobs"]for r in fixture_roles)}.'+receipt_summary+' Whole jobs include startup, decompression, delta resolution, CRC transfers and waiting; checks are outside timing. Fixture preparation, qualification, selection and rollout overhead are charged; timed audits stay separate. Historical authoring remains unpaid; harness, reporting and billing costs remain excluded, so full agent payback is unestablished. No new source proposal or compiler change. Shared host, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
