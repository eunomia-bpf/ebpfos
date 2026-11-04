#!/usr/bin/env python3
"""Measure resident qualification,8192 paired future jobs and the carried historical ledger."""
import argparse,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,report_dir=None):
 dest=Path(report_dir)if report_dir else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[];checked=boundaries=0;decisions=[];horizon=plan['future_jobs']
 for previous in plan.get('prior_runs',[]):
  previous=Path(previous);old=record(previous/'state.json.gz');rows.append(dict(kind='prior_failure',source=str(previous.relative_to(ROOT)),KVM_boots=old['KVM_boots'],message=' '.join(old.get('error','').split()),charged_ns=record(previous/'clock.json.gz')['ns']))
 for case in plan['cases']:
  fixture=record(raw/('fixture-'+case+'.json.gz'))if(raw/('fixture-'+case+'.json.gz')).exists()else{};rows.append(dict(kind='fixture',case=case,**fixture))
  if plan.get('future_fixtures')and(raw/('future-fixture-'+case+'.json.gz')).exists():rows.append(dict(kind='future_fixture',case=case,**record(raw/('future-fixture-'+case+'.json.gz'))))
  for copy in [1,2]:
   populations={}
   for stage in ['calibration','future']:
    run=raw/f'{case}-{stage}-{copy}'
    if not(run/'control.rc.gz').is_file():continue
    job_fixture=record(raw/('future-fixture-'+case+'.json.gz'))if stage=='future'and plan.get('future_fixtures')else fixture
    rc=int(gzip.decompress((run/'control.rc.gz').read_bytes()));jobs=table(run/'jobs.csv.gz')if(run/'jobs.csv.gz').is_file()else[];checks=table(run/'checks.csv.gz')if(run/'checks.csv.gz').is_file()else[];checked+=len(jobs);boundaries+=len(checks);rows.append(dict(kind='boot',case=case,copy=copy,stage=stage,result=rc))
    if any(r['index_match']!='1'or r['hash']!=job_fixture['expected_hash']or int(r['index_bytes'])!=job_fixture['index_bytes']for r in jobs):raise ValueError('Git output mismatch')
    if any(r['expected']!=r['result']for r in checks):raise ValueError('CRC boundary mismatch')
    if any(r['phase']!='builtin'and any(int(r[k])<=0 for k in ['calls','bytes','commands'])for r in jobs):raise ValueError('missing CRC execution')
    if any(r['compiled']!=str(int(r['role']!='oracle'))or int(r['version'])!={'base':1,'builtin':1,'unchanged':2,'proposal':3}[r['phase']]for r in jobs):raise ValueError('wrong execution mode or version')
    if rc:continue
    if table(run/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
    if len(jobs)!=(160 if stage=='calibration'else horizon*2+(horizon//16)*2)or len(checks)!=120:raise ValueError('incomplete job population')
    transitions=table(run/'transitions.csv.gz')
    for entry in transitions:rows.append(dict(kind='manager_operation',case=case,copy=copy,stage=stage,**entry))
    if stage=='calibration':
     if [(r['phase'],r['operation'])for r in transitions]!=([(p,str(op))for p in (['unchanged','proposal']if copy==1 else['proposal','unchanged'])for op in [0,1,2]]+[('restore',str(op))for unused in range(2)for op in [3,4]]):raise ValueError('calibration did not retain exactly two publications')
    else:
     selected_phase=next(r['phase']for r in jobs if r['role']=='selected')
     if selected_phase=='proposal':
      publication=[r for r in transitions if r['phase']=='proposal']
      if [r['operation']for r in publication]!=['0','1','2']or len({(r['crc'],r['calls'])for r in publication})!=1 or int(publication[0]['calls'])!=40 or int(publication[0]['crc'])==0:raise ValueError('exercised state did not survive publication')
    populations[stage]=jobs
    for role,phase in sorted({(r['role'],r['phase'])for r in jobs}):
     group=[r for r in jobs if(r['role'],r['phase'])==(role,phase)];values=[int(r['job_ns'])for r in group];rows.append(dict(kind='price',case=case,copy=copy,stage=stage,role=role,phase=phase,jobs=len(group),median_ns=statistics.median(values),q25_ns=statistics.quantiles(values,n=4,method='inclusive')[0],q75_ns=statistics.quantiles(values,n=4,method='inclusive')[2]))
     if stage=='future':
      for offset in range(0,len(group),64):
       part=group[offset:offset+64];rows.append(dict(kind='future_window',case=case,copy=copy,role=role,phase=phase,start=part[0]['block'],jobs=len(part),total_ns=sum(int(r['job_ns'])for r in part),median_ns=statistics.median(int(r['job_ns'])for r in part)))
   if set(populations)!=set(['calibration','future']):continue
   cal=populations['calibration'];future=populations['future'];d=table(raw/f'{case}-{copy}/decision.csv.gz')[0];cost=record(raw/f'{case}-{copy}/costs.json.gz');groups={p:{int(r['block']):int(r['job_ns'])for r in cal if r['role']=='calibration'and r['phase']==p}for p in ['base','unchanged','proposal']}
   if any(set(v)!=set(range(32))for v in groups.values()):raise ValueError('calibration differs')
   upper=lambda values:sorted(values)[len(values)//2];a,b,c=[upper(list(groups[p].values()))for p in ['base','unchanged','proposal']];wins=[sum(groups['proposal'][i]*100<=groups[p][i]*95 for i in range(32))for p in ['base','unchanged']];credit=max(0,min(a,b)-c)*horizon;perf=c*100<=a*95 and c*100<=b*95 and min(wins)>=24;keep=int(perf and credit>=int(d['reuse_fee_used_ns']));hist=int(perf and credit>=int(d['history_fee_used_ns']))
   if keep!=int(d['keep_reuse'])or hist!=int(d['keep_history'])or credit!=int(d['credit_ns'])or wins!=[int(d['original_wins']),int(d['unchanged_wins'])]:raise ValueError('selection rule differs')
   indexed={(r['role'],int(r['block'])):r for r in future if r['role']in ['reference','selected']}
   if len(indexed)!=horizon*2:raise ValueError('future pairs incomplete')
   expected_order=[]
   for block in range(horizon):
    if block%16==0:
     expected_order.extend([('oracle',phase,block)for phase in (['base','builtin']if(block//16+copy)&1 else['builtin','base'])])
    pair=[('reference','base',block),('selected','proposal'if keep else'base',block)]
    expected_order.extend(pair if(block+copy)&1 else pair[::-1])
   if[(r['role'],r['phase'],int(r['block']))for r in future]!=expected_order:raise ValueError('future pairing or native-audit order differs')
   savings=[]
   for block in range(horizon):
    selected=indexed['selected',block];reference=indexed['reference',block]
    if selected['phase']!=('proposal'if keep else'base')or reference['phase']!='base'or selected['compiled']!='1'or reference['compiled']!='1':raise ValueError('wrong future version')
    savings.append(int(reference['job_ns'])-int(selected['job_ns']))
   timing=sum(int(r['job_ns'])for r in future);overhead=cost['future_wall_ns']-timing;observed_difference=sum(savings);saved=observed_difference if keep else 0;net=saved-cost['qualification_actual_ns']-overhead;history_net=net-plan['historical_charge_ns'];oracle=sum(int(r['job_ns'])for r in future if r['role']=='oracle');reference=sum(int(r['job_ns'])for r in future if r['role']=='reference');selected=sum(int(r['job_ns'])for r in future if r['role']=='selected')
   audit={p:[int(r['job_ns'])/int(indexed['selected',int(r['block'])]['job_ns'])for r in future if r['role']=='oracle'and r['phase']==p]for p in ['base','builtin']}
   item=dict(kind='decision',case=case,copy=copy,reuse_keep=keep,history_keep=hist,performance=int(perf),original_wins=wins[0],unchanged_wins=wins[1],gain_percent=100*(1-c/a),unchanged_gain_percent=100*(1-c/b),projected_credit_ns=credit,decision_reuse_fee_ns=d['reuse_fee_used_ns'],decision_history_fee_ns=d['history_fee_used_ns'],shared_preparation_ns=cost['shared_preparation_ns'],calibration_wall_ns=cost['calibration_wall_ns'],calibration_job_ns=sum(int(r['job_ns'])for r in cal),calibration_manager_ns=sum(int(r['elapsed_ns'])for r in table(raw/f'{case}-calibration-{copy}/transitions.csv.gz')),selection_wall_ns=cost['decision_wall_ns'],qualification_actual_ns=cost['qualification_actual_ns'],future_overhead_ns=overhead,observed_pair_difference_ns=observed_difference,realized_savings_ns=saved,accounted_reuse_net_ns=net,history_net_of_actual_rollout_ns=history_net,future_audit_reference_ns=reference,future_audit_native_ns=oracle,future_selected_ns=selected,observed_future_gain_percent=100*(1-selected/reference),credited_future_gain_percent=(100*(1-selected/reference)if keep else 0),paired_savings_positive=sum(v>0 for v in savings),future_selected_jobs=horizon,future_ratio_native=statistics.median(1/v for v in audit['base']),future_ratio_zlib=statistics.median(1/v for v in audit['builtin']),cost_scope='current qualification+rollout overhead charged; future counterfactual/native timed audit jobs separate; rejected unchanged clones receive0 optimization credit; research harness/reporting/billing excluded; carried historical charge remains in second ledger');rows.append(item);decisions.append(item)
 for key in ['source_run','fixtures','selected_before_run_ns','historical_charge_ns','history_scope','reuse_scope','exclusions','orders']:rows.append(dict(kind='protocol',metric=key,value=plan[key]))
 if(raw/'publication-worker-readback.json.gz').is_file():
  observation=record(raw/'publication-worker-readback.json.gz');rows.append(dict(kind='publication_recovery',time_ns=observation['time_ns'],previous_managed_session=observation['previous_managed_session'],previous_pid=observation['previous_pid'],previous_pid_absent=observation['previous_pid_absent'],message=observation['previous_session_lookup'],cause=observation['cause'],new_KVM_boots=0))
  rows.extend(dict(kind='detached_worker_observation',time_ns=observation['time_ns'],**worker)for worker in observation['workers'])
 if(raw/'policy-replay.json.gz').is_file():rows.extend(dict(kind='historical_policy_replay',**r)for r in record(raw/'policy-replay.json.gz')['controls'])
 if(raw/'input-readback.json.gz').is_file():rows.append(dict(kind='reused_inputs',**record(raw/'input-readback.json.gz')))
 if(raw/'source-context.json.gz').is_file():rows.append(dict(kind='compiler',metric='reused_source_key',value=record(raw/'source-context.json.gz')['compiler_identity']['source_key'],scope='retained compiled components; no recompilation'))
 for p in sorted(raw.glob('*-command.json.gz')):
  value=record(p)
  if'image_sha256'in value:rows.append(dict(kind='image',source=p.name,sha256=value['image_sha256']))
 for metric,value in [('KVM_boots',state['KVM_boots']),('checked_Git_jobs',checked),('CRC_boundaries',boundaries),('decisions',len(decisions)),('reuse_keeps',sum(r['reuse_keep']for r in decisions)),('history_keeps',sum(r['history_keep']for r in decisions)),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 outcomes=[]
 for case in plan['cases']:
  group=[r for r in decisions if r['case']==case]
  if group:outcomes.append(f'{case}: performance passes {sum(r["performance"]for r in group)}/{len(group)}, reuse keeps {sum(r["reuse_keep"]for r in group)}/{len(group)}, credited future-job gains {min(r["credited_future_gain_percent"]for r in group):+.2f}–{max(r["credited_future_gain_percent"]for r in group):+.2f}%, realized savings {min(r["realized_savings_ns"]for r in group)/1e9:+.2f}–{max(r["realized_savings_ns"]for r in group)/1e9:+.2f}s, accounted reuse net {min(r["accounted_reuse_net_ns"]for r in group)/1e9:+.2f}–{max(r["accounted_reuse_net_ns"]for r in group)/1e9:+.2f}s, selected jobs {min(r["future_ratio_native"]for r in group):.3f}–{max(r["future_ratio_native"]for r in group):.3f}x native-source and {min(r["future_ratio_zlib"]for r in group):.3f}–{max(r["future_ratio_zlib"]for r in group):.3f}x native-zlib time')
 pack_scope=('on two copies using a distinct preselected future uniform 2 MiB pack after calibration'if plan.get('future_fixtures')else'on two copies of the fixed uniform 2 MiB pack')
 if plan['cases']==['source']:pack_scope=('on two copies using a distinct preselected future source-excerpt pack after calibration'if plan.get('future_fixtures')else'on two copies of the fixed source-excerpt pack')
 text=('Resident CRC reuse over 8,192 jobs through unmodified Git index-pack and a public zlib adapter, '+pack_scope+'; '+'; '.join(outcomes)+'. 'if outcomes else'No complete reuse outcome; '+' '.join(state.get('error','incomplete').split()).split('    5 |',1)[0]+'. ')+f'{state["KVM_boots"]} KVM boots check {checked:,} exact pack/index jobs and {boundaries} CRC boundaries. Same candidate bytes, 5%/24-of32 two-control rule and 8,192-job horizon; original/selected future jobs alternate in separate linked instances, with native audits every 16th job. Reuse costs include measured preparation, qualification, selection and rollout overhead. Three separately loaded calibration instances remain resident; allocation order reverses by copy. Future reference/selected instances remain resident; publication preserves exercised CRC/call fields. Timed reference/native audit jobs are separate. The {plan["historical_charge_ns"]/1e9:,.1f}s carried authoring charge remains: the historical-cost rule would keep {sum(r["history_keep"]for r in decisions)}/{len(decisions)}. Earlier research trials, harness construction, reporting and billing remain excluded; full agent payback is not established. Shared-host fixture, generic verifier extensions and subprogram cap 2,048 versus upstream 256; no whole-kernel benefit claim. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`{('; prior '+', '.join('`'+str(Path(p).relative_to(ROOT))+'/`'for p in plan.get('prior_runs',[])))if plan.get('prior_runs')else''}.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
