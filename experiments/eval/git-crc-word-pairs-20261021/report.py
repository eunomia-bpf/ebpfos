#!/usr/bin/env python3
"""Report paired CRC updates from one wide load, charged costs and workload prices."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'proposal-plan.json.gz');state=record(raw/'state.json.gz');rows=[];child=raw/(record(raw/'rollout-path.json.gz')['relative_path']if(raw/'rollout-path.json.gz').exists()else'resident')
 if(child/'state.json.gz').exists():
  spec=importlib.util.spec_from_file_location('word_pairs_resident_reader',HERE.parent/'git-crc-resident-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(child,dest);rows=list(csv.DictReader(io.StringIO((dest/'results.csv').read_text())))
 if(child/'state.json.gz').exists():state['KVM_boots']=record(child/'state.json.gz')['KVM_boots']
 decisions=[r for r in rows if r['kind']=='decision'];counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 for row in decisions:
  audits=int(row['future_audit_reference_ns'])+int(row['future_audit_native_ns']);rows.append(dict(kind='observed_audit_ledger',case=row['case'],copy=row['copy'],balance_after_observed_audits_ns=int(row['accounted_reuse_net_ns'])-audits,balance_after_audits_and_history_ns=int(row['accounted_reuse_net_ns'])-audits-plan['history_charge_ns'],scope='all observed timed reference/native audit jobs charged in addition to the current proposal/reuse ledger; no extrapolation'))
 for key,value in plan.items():rows.append(dict(kind='proposal_protocol',metric=key,value=value))
 rows.append(dict(kind='compiler_roles',metric='context_packager',value='current helper rebuilt by the measured preparation; exact binary and dependency sources retained in compiled/work.tar.gz; module source key identifies restored lowering passes, not this helper'))
 if(raw/'handoff-repair.json.gz').exists():rows.append(dict(kind='prior_orchestration_failure',**record(raw/'handoff-repair.json.gz')))
 if(raw/'external-scratch.json.gz').exists():rows.append(dict(kind='scratch_storage',**record(raw/'external-scratch.json.gz')))
 if(raw/'current-prefix.json.gz').exists():rows.append(dict(kind='current_authoring_build',metric='charged_ns',value=record(raw/'current-prefix.json.gz')['ns']))
 if(raw/'compiled/extended-native.csv.gz').exists():rows.extend(dict(kind='extended_native_control',**item)for item in csv.DictReader(io.StringIO(gzip.decompress((raw/'compiled/extended-native.csv.gz').read_bytes()).decode())))
 if(raw/'folio-frontier.json.gz').exists():rows.append(dict(kind='witnessed_frontier',**record(raw/'folio-frontier.json.gz')))
 compiled=all((raw/'compiled'/(name+'.o.gz')).exists()for name in ['base','unchanged','proposal']);rows.append(dict(kind='proposal_count',metric='host_compiled_all_arms',value=compiled));rows.append(dict(kind='proposal_count',metric='actual_KVM_attempts',value=state['KVM_boots']))
 proposal_jobs=sum(int(r['jobs'])for r in rows if r['kind']=='price'and r.get('stage')=='calibration'and r.get('phase')=='proposal');future_proposal_jobs=sum(int(r['jobs'])for r in rows if r['kind']=='price'and r.get('stage')=='future'and r.get('role')=='selected'and r.get('phase')=='proposal');rows.extend([dict(kind='proposal_count',metric='proposal_Git_calibration_jobs',value=proposal_jobs),dict(kind='proposal_count',metric='proposal_future_jobs',value=future_proposal_jobs)])
 for path in sorted((raw/'compiled').glob('*-symbols.log.gz')):
  for line in gzip.decompress(path.read_bytes()).decode().splitlines():
   parts=line.split()
   if len(parts)>=4 and parts[1]in ['T','t']and parts[0]in ['crc32_le','rt_crc_apply']:rows.append(dict(kind='BPF_code_size',arm=path.name.removesuffix('-symbols.log.gz'),function=parts[0],instruction_slots=int(parts[-1],16)//8,scope='host-emitted ELF symbol bytes/8; BPF slots, not processed verifier instructions or native JIT bytes'))
 failures=[]
 for path in sorted((raw/'compiled').glob('*.log.gz')):
  data=gzip.decompress(path.read_bytes()).decode(errors='replace');head=data.splitlines()[0]if data else''
  try:meta=json.loads(head)
  except ValueError:continue
  if meta.get('rc'):rows.append(dict(kind='compiler_failure',stage=path.name.removesuffix('.log.gz'),returncode=meta['rc'],message=' '.join(data.splitlines()[1:])[-1500:]));failures.append(path.name.removesuffix('.log.gz')+': '+' '.join(data.splitlines()[1:])[-300:])
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']));failures.append(' '.join(state['error'].split())[-300:])
 for path in sorted(child.glob('uniform-*/stderr.gz')):
  text=gzip.decompress(path.read_bytes()).decode(errors='replace').strip()
  if text:rows.append(dict(kind='guest_stderr',source=str(path.relative_to(raw)),message=text[-1500:]));failures.append(' '.join(text.split())[-300:])
 span=lambda key,scale=1,fmt='.2f':format(min(float(r[key])for r in decisions)/scale,fmt)+'–'+format(max(float(r[key])for r in decisions)/scale,fmt)
 if decisions:
  gain_description=(f'calibration jobs {abs(max(float(r["gain_percent"])for r in decisions)):.2f}–{abs(min(float(r["gain_percent"])for r in decisions)):.2f}% slower than slicing4'if max(float(r['gain_percent'])for r in decisions)<0 else f'calibration gains {span("gain_percent")}% versus slicing4')
  outcome=f'The fixed 5%/24-of32 timing rule passes {sum(int(r["performance"])for r in decisions)}/{len(decisions)}, and the 8,192-job cost rule retains {sum(int(r["reuse_keep"])for r in decisions)}/{len(decisions)}: {gain_description}, projected credit {span("projected_credit_ns",1e9)}s against {span("decision_reuse_fee_ns",1e9)}s fees. Credited future gains {span("credited_future_gain_percent")}%; accounted current net {span("accounted_reuse_net_ns",1e9)}s. Retained jobs cost {span("future_ratio_native",fmt=".3f")}x native Linux-source/{span("future_ratio_zlib",fmt=".3f")}x native-zlib. '
 else:outcome='No completed price; '+(' | '.join(failures[:2])if failures else state['phase'])+'. '
 native_cases=sum(int(r['cases'])for r in rows if r['kind']=='extended_native_control'and r['errors']=='0');host_summary=(f'Extended native host controls pass {native_cases:,} cases, including offsets0..7, guard-page endings and null/zero length; they supply no KVM evidence.'if native_cases else'No completed extended native control.')
 code={r['arm']:r['instruction_slots']for r in rows if r['kind']=='BPF_code_size'and r['function']=='crc32_le'};size=(f' CRC code changes {code["base"]}→{code["proposal"]} BPF slots.'if set(code)=={'base','unchanged','proposal'}else'')
 if decisions:
  outcome=f'Gains {span("gain_percent")}%; the fixed 5%/24-of32 timing rule passes {sum(int(r["performance"])for r in decisions)}/{len(decisions)}; the 8,192-job cost rule keeps {sum(int(r["reuse_keep"])for r in decisions)}/{len(decisions)}. Projected credit {span("projected_credit_ns",1e9)}s versus {span("decision_reuse_fee_ns",1e9)}s fees; current net {span("accounted_reuse_net_ns",1e9)}s. Retained baseline jobs take {span("future_ratio_native",fmt=".3f")}x native Linux-source/{span("future_ratio_zlib",fmt=".3f")}x zlib time. '
 prefix=record(raw/'current-prefix.json.gz')['ns']/1e9 if(raw/'current-prefix.json.gz').exists()else 0
 text=('One eight-byte input load feeds two four-byte CRC updates; typed exports, owned state and 4KiB tables stay fixed.'+size+' '+outcome+f'{state["KVM_boots"]} KVM guests check {int(counts.get("checked_Git_jobs",0)):,} exact Git jobs/{counts.get("CRC_boundaries",0)} CRC boundaries; proposal jobs {proposal_jobs} calibration/{future_proposal_jobs} future. Native host controls pass {native_cases:,} cases, including unaligned and guard-page endings. Current authoring/build prefix {prefix:.2f}s is charged; historical {plan["history_charge_ns"]/1e9:,.1f}s unpaid. Timed audits stay separate; earlier trials/reporting/billing remain unpriced, full agent payback unestablished. Shared host, frozen passes/captured context helper, custom generic-check guest cap2,048 versus upstream256. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n')

 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
