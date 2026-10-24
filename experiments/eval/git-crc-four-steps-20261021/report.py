#!/usr/bin/env python3
"""Report source qualification, optional retained rollout and the charged prefix."""
import argparse,csv,gzip,importlib.util,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True)
 plan=record(raw/'proposal-plan.json.gz');state=record(raw/'state.json.gz');child=raw/'resident';rows=[];decisions=[];checked=boundaries=0
 if(child/'state.json.gz').exists():
  state['KVM_boots']=record(child/'state.json.gz')['KVM_boots']
  spec=importlib.util.spec_from_file_location('four_steps_resident_reader',HERE.parent/'git-crc-resident-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
  intermediate=ROOT/'.build/wk-whole-kernel/four-steps-reader'/raw.name;reader.report(child,intermediate);rows=table(child/'report.csv.gz')
  checked=int(next(r['value']for r in rows if r['kind']=='count'and r['metric']=='checked_Git_jobs'));boundaries=int(next(r['value']for r in rows if r['kind']=='count'and r['metric']=='CRC_boundaries'))
  for copy in [1,2]:
   episode=child/f'uniform-{copy}';decision_path=episode/'decision.csv.gz'
   if not decision_path.exists():continue
   d=table(decision_path)[0];calibration=child/f'uniform-calibration-{copy}';jobs=table(calibration/'jobs.csv.gz');cost_path=episode/'costs.json.gz'
   if not cost_path.exists():
    rows.append(dict(kind='incomplete_rollout_accounting',copy=copy,**d));continue
   cost=record(cost_path)
   groups={phase:{int(r['block']):int(r['job_ns'])for r in jobs if r['role']=='calibration'and r['phase']==phase}for phase in ['base','unchanged','proposal']}
   if any(set(values)!=set(range(32))for values in groups.values()):raise ValueError('incomplete calibration')
   upper=lambda values:sorted(values)[len(values)//2]
   a,b,c=[upper(list(groups[p].values()))for p in ['base','unchanged','proposal']]
   wins=[sum(groups['proposal'][block]*100<=groups[phase][block]*95 for block in range(32))for phase in ['base','unchanged']]
   credit=max(0,min(a,b)-c)*8192;performance=int(c*100<=a*95 and c*100<=b*95 and min(wins)>=24);keep=int(performance and credit>=int(d['reuse_fee_used_ns']));history_keep=int(performance and credit>=int(d['history_fee_used_ns']))
   if keep!=int(d['keep_reuse'])or history_keep!=int(d['keep_history'])or performance!=int(d['performance'])or wins!=[int(d['original_wins']),int(d['unchanged_wins'])]or credit!=int(d['credit_ns']):raise ValueError('fixed selection rule differs')
   future=child/f'uniform-future-{copy}';actual_future=0;savings=0;future_overhead=0;native_ratio=zlib_ratio=''
   if not keep:
    if not cost['future_skipped']or future.exists()or cost['future_wall_ns']:raise ValueError('rejected proposal ran future work')
   else:
    rollout=next(r for r in rows if r['kind']=='decision'and r['copy']==str(copy));actual_future=int(rollout['future_selected_jobs']);savings=int(rollout['realized_savings_ns']);future_overhead=int(rollout['future_overhead_ns']);native_ratio=rollout['future_ratio_native'];zlib_ratio=rollout['future_ratio_zlib']
   indexed={(r['role'],r['phase'],int(r['block'])):r for r in jobs}
   if len(indexed)!=160:raise ValueError('calibration population differs')
   native=[int(indexed['calibration','proposal',block]['job_ns'])/int(indexed['oracle','base',block]['job_ns'])for block in range(32)]
   zlib=[int(indexed['calibration','proposal',block]['job_ns'])/int(indexed['oracle','builtin',block]['job_ns'])for block in range(32)]
   item=dict(kind='qualification_decision',copy=copy,performance=performance,reuse_keep=keep,history_keep=history_keep,gain_percent=100*(1-c/a),unchanged_gain_percent=100*(1-c/b),original_wins=wins[0],unchanged_wins=wins[1],original_median_ns=a,unchanged_median_ns=b,proposal_median_ns=c,projected_credit_ns=credit,decision_reuse_fee_ns=int(d['reuse_fee_used_ns']),decision_history_fee_ns=int(d['history_fee_used_ns']),qualification_actual_ns=cost['qualification_actual_ns'],proposal_calibration_native_ratio=statistics.median(native),proposal_calibration_zlib_ratio=statistics.median(zlib),future_selected_jobs=actual_future,realized_savings_ns=savings,future_overhead_ns=future_overhead,accounted_reuse_net_ns=savings-cost['qualification_actual_ns']-future_overhead,future_ratio_native=native_ratio,future_ratio_zlib=zlib_ratio)
   rows.append(item);decisions.append(item)
   for r in jobs:rows.append(dict(kind='calibration_job',copy=copy,**r))
 if plan.get('existing_proposal'):
  if(raw/'retained-reader-control.json.gz').exists():rows.append(dict(kind='retained_reader_control',**record(raw/'retained-reader-control.json.gz')))
  for r in list(rows):
   if r['kind']=='decision':
    audits=int(r['future_audit_reference_ns'])+int(r['future_audit_native_ns']);rows.append(dict(kind='observed_audit_ledger',copy=r['copy'],audit_job_ns=audits,balance_after_observed_audits_ns=int(r['accounted_reuse_net_ns'])-audits,balance_after_audits_and_history_ns=int(r['accounted_reuse_net_ns'])-audits-plan['history_charge_ns']))
 for key,value in plan.items():rows.append(dict(kind='proposal_protocol',metric=key,value=value))
 for name in ['current-prefix','external-scratch']:
  if(raw/(name+'.json.gz')).exists():rows.append(dict(kind=name,**record(raw/(name+'.json.gz'))))
 if(raw/'compiled/extended-native.csv.gz').exists():rows.extend(dict(kind='extended_native_control',**r)for r in table(raw/'compiled/extended-native.csv.gz'))
 for path in sorted((raw/'compiled').glob('*-symbols.log.gz')):
  for line in gzip.decompress(path.read_bytes()).decode().splitlines():
   parts=line.split()
   if len(parts)>=4 and parts[1]in ['T','t']and parts[0]in ['crc32_le','rt_crc_apply']:rows.append(dict(kind='BPF_code_size',arm=path.name.removesuffix('-symbols.log.gz'),function=parts[0],instruction_slots=int(parts[-1],16)//8,scope='host ELF symbol bytes/8; not verifier work or JIT bytes'))
 rows.append(dict(kind='compiler_roles',metric='context_packager',value='pre-existing compiled objects/context reused; no helper rebuilt this episode'if plan.get('existing_proposal')else'rebuilt current helper and dependencies retained; restored pass source key does not identify this helper'))
 proposal_cal=sum(int(r['jobs'])for r in rows if r['kind']=='price'and r.get('stage')=='calibration'and r.get('phase')=='proposal');future_jobs=sum(r['future_selected_jobs']for r in decisions)
 for key,value in dict(actual_KVM_attempts=state['KVM_boots'],checked_Git_jobs=checked,CRC_boundaries=boundaries,proposal_calibration_jobs=proposal_cal,proposal_future_jobs=future_jobs).items():rows.append(dict(kind='proposal_count',metric=key,value=value))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 if state['complete']:
  if len(decisions)!=2 or state['KVM_boots']!=2+sum(r['reuse_keep']for r in decisions)or checked!=320+17408*sum(r['reuse_keep']for r in decisions)or boundaries!=240+120*sum(r['reuse_keep']for r in decisions):raise ValueError('qualification/rollout population differs')
  span=lambda key,scale=1,fmt='.2f':format(min(float(r[key])for r in decisions)/scale,fmt)+'–'+format(max(float(r[key])for r in decisions)/scale,fmt)
  outcome=f'Calibration gains {span("gain_percent")}% against slicing4; fixed timing passes {sum(r["performance"]for r in decisions)}/2 and cost keeps {sum(r["reuse_keep"]for r in decisions)}/2. Projected credit is {span("projected_credit_ns",1e9)}s versus {span("decision_reuse_fee_ns",1e9)}s fees. Proposal qualification jobs cost {span("proposal_calibration_native_ratio",fmt=".3f")}x native Linux-source/{span("proposal_calibration_zlib_ratio",fmt=".3f")}x zlib. Realized savings {span("realized_savings_ns",1e9)}s; accounted net {span("accounted_reuse_net_ns",1e9)}s. '
 else:outcome='No completed qualification: '+' '.join(state.get('error',state['phase']).split())+'. '
 code={r['arm']:r['instruction_slots']for r in rows if r['kind']=='BPF_code_size'and r['function']=='crc32_le'};size=f' CRC code {code["base"]}→{code["proposal"]} BPF slots.'if 'base'in code and'proposal'in code else''
 cases=sum(int(r['cases'])for r in rows if r['kind']=='extended_native_control'and r['errors']=='0');prefix=record(raw/'current-prefix.json.gz')['ns']/1e9 if(raw/'current-prefix.json.gz').exists()else 0
 text=plan.get('proposal_report_intro','A complete C++ CRC variant performs four four-byte updates per iteration with the same 4 KiB tables, typed export and owned state.')+size+' '+outcome+f'{state["KVM_boots"]} KVM attempts check {checked:,} exact Git jobs/{boundaries} CRC boundaries; proposal jobs {proposal_cal} qualification/{future_jobs} future. Rejections stop after qualification under the unchanged 5%/24-of32 and 8,192-job rules. Native host controls pass {cases:,} cases. Current authoring/build prefix {prefix:.2f}s is charged; historical {plan["history_charge_ns"]/1e9:,.1f}s remains unpaid. Earlier trials, later reporting and billing remain unpriced; full agent payback is unestablished. Shared host, captured passes/context helper, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if plan.get('existing_proposal'):
  if state['complete']:
   outcome=f'Timing passes {sum(r["performance"]for r in decisions)}/2 and cost keeps {sum(r["reuse_keep"]for r in decisions)}/2 under the fixed 5%/24-of32 and 8,192-job rules. Episodes realize {span("realized_savings_ns",1e9)}s savings and {span("accounted_reuse_net_ns",1e9)}s bounded reuse net. '
   retained=[r for r in decisions if r['reuse_keep']]
   if retained:
    def future_span(key):
     values=[float(r[key])for r in retained];return f'{min(values):.3f}–{max(values):.3f}'
    outcome+=f'Selected future jobs cost {future_span("future_ratio_native")}x native Linux-source/{future_span("future_ratio_zlib")}x zlib. '
  audit_values=[int(r['balance_after_observed_audits_ns'])/1e9 for r in rows if r['kind']=='observed_audit_ledger'];audit_summary=(f' Including observed audits, net is {min(audit_values):.2f}–{max(audit_values):.2f}s.'if audit_values else'')
  text='The conditional runner reuses the existing four-byte CRC proposal and previously measured future uniform pack through unmodified Git index-pack. '+outcome+f'{state["KVM_boots"]} KVM attempts check {checked:,} exact Git jobs/{boundaries} CRC boundaries; proposal jobs {proposal_cal} qualification/{future_jobs} future. Existing compiled/native objects are reused; no source compiler run or new source proposal. Preparation, qualification, selection and rollout overhead are charged. Timed reference/native audit jobs have a separate ledger.'+audit_summary+f' Pre-episode research/planning and later reporting/billing stay excluded. Historical {plan["history_charge_ns"]/1e9:,.1f}s remains unpaid; bounded reuse net is not full agent net. Shared host, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
