#!/usr/bin/env python3
"""Read the mixed-workload qualification, executed rollout and separate audit debt."""
import argparse,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');facts=record(raw/'pack-fixtures.json.gz');rows=[];decisions=[];checked=boundaries=requests=calls=proposal_future=0
 for copy in [1,2]:
  cal=raw/f'mixed-calibration-{copy}';episode=raw/f'mixed-{copy}'
  if not(cal/'jobs.csv.gz').exists():continue
  jobs=table(cal/'jobs.csv.gz');indexed={(j['role'],j['phase'],int(j['block'])):j for j in jobs}
  if len(jobs)!=160 or len(indexed)!=160:raise ValueError('incomplete calibration')
  groups={phase:[int(indexed['calibration',phase,b]['job_ns'])for b in range(32)]for phase in ['base','unchanged','proposal']};a,b,c=[sorted(groups[p])[16]for p in groups];wins=[sum(groups['proposal'][i]*100<=groups[p][i]*95 for i in range(32))for p in ['base','unchanged']];performance=int(c*100<=min(a,b)*95 and min(wins)>=24);credit=max(0,min(a,b)-c)*8192
  if not(episode/'decision.csv.gz').exists():continue
  decision=table(episode/'decision.csv.gz')[0];cost=record(episode/'costs.json.gz');keep=int(performance and credit>=int(decision['reuse_fee_used_ns']));history_keep=int(performance and credit>=int(decision['history_fee_used_ns']))
  expected=dict(performance=performance,keep_reuse=keep,keep_history=history_keep,original_wins=wins[0],unchanged_wins=wins[1],original_ns=a,unchanged_ns=b,proposal_ns=c,credit_ns=credit,future_jobs=8192)
  if any(int(decision[k])!=v for k,v in expected.items()):raise ValueError('fixed decision differs')
  if cost['qualification_actual_ns']!=cost['shared_preparation_ns']+cost['calibration_wall_ns']+cost['decision_wall_ns']:raise ValueError('qualification accounting differs')
  future=raw/f'mixed-future-{copy}';future_jobs=[];savings=overhead=0;native_ratio=zlib_ratio=''
  if not keep:
   if future.exists()or not cost['future_skipped']or cost['future_wall_ns']:raise ValueError('rejection ran future jobs')
  else:
   future_jobs=table(future/'jobs.csv.gz');pairs={(j['role'],int(j['block'])):int(j['job_ns'])for j in future_jobs if j['role']in ['reference','selected']};audits={(j['phase'],int(j['block'])):int(j['job_ns'])for j in future_jobs if j['role']=='oracle'}
   if len(future_jobs)!=17408 or len(pairs)!=16384 or len(audits)!=1024:raise ValueError('future population differs')
   savings=sum(pairs['reference',i]-pairs['selected',i]for i in range(8192));overhead=cost['future_wall_ns']-sum(int(j['job_ns'])for j in future_jobs)
   if overhead<0:raise ValueError('future wall is less than jobs')
   native_ratio=statistics.median(pairs['selected',i]/audits['base',i]for i in range(0,8192,16));zlib_ratio=statistics.median(pairs['selected',i]/audits['builtin',i]for i in range(0,8192,16));proposal_future+=8192
   for pack in ['uniform','source','delta']:
    blocks=[i for i in range(8192)if ['uniform','uniform','source','delta'][(i+i//16)%4]==pack];original=sum(pairs['reference',i]for i in blocks);selected=sum(pairs['selected',i]for i in blocks)
    rows.append(dict(kind='observed_pack_benefit',copy=copy,pack=pack,jobs=len(blocks),reference_ns=original,selected_ns=selected,realized_savings_ns=original-selected,gain_percent=100*(1-selected/original),scope='matched executed future jobs;forced component difference before episode costs'))
   for phase in ['base','builtin']:
    for pack in ['all','uniform','source','delta']:
     blocks=[i for i in range(0,8192,16)if pack=='all'or ['uniform','uniform','source','delta'][(i+i//16)%4]==pack];ratios=[pairs['selected',i]/audits[phase,i]for i in blocks]
     rows.append(dict(kind='future_native_comparison',copy=copy,pack=pack,native='native-source'if phase=='base'else'native-zlib',paired_jobs=len(blocks),ratio_means=sum(pairs['selected',i]for i in blocks)/sum(audits[phase,i]for i in blocks),paired_ratio_median=statistics.median(ratios),paired_ratio_p95=sorted(ratios)[(95*len(ratios)+99)//100-1],scope='paired audit blocks;pack populations kept separate;not individual-request bounds'))
   audit_ns=sum(pairs['reference',i]for i in range(8192))+sum(audits.values());net=savings-cost['qualification_actual_ns']-overhead;rows.append(dict(kind='observed_audit_ledger',copy=copy,audit_job_ns=audit_ns,balance_after_observed_audits_ns=net-audit_ns,balance_after_audits_and_history_ns=net-audit_ns-plan['historical_charge_ns']))
   balance=-cost['qualification_actual_ns']-overhead;last_negative=0
   for i in range(8192):
    balance+=pairs['reference',i]-pairs['selected',i]
    if balance<0:last_negative=i+1
   rows.append(dict(kind='observed_reuse_recovery',copy=copy,observed_jobs=8192,charged_ns=cost['qualification_actual_ns']+overhead,first_observed_prefix_with_all_later_balances_nonnegative=last_negative+1 if last_negative<8192 else'none_observed',final_balance_ns=balance,scope='observed prefixes; all qualification/rollout overhead charged upfront; no horizon forecast'))
  item=dict(kind='qualification_decision',copy=copy,performance=performance,reuse_keep=keep,history_keep=history_keep,original_wins=wins[0],unchanged_wins=wins[1],gain_percent=100*(1-c/a),unchanged_gain_percent=100*(1-c/b),original_median_ns=a,unchanged_median_ns=b,proposal_median_ns=c,projected_credit_ns=credit,decision_reuse_fee_ns=decision['reuse_fee_used_ns'],decision_history_fee_ns=decision['history_fee_used_ns'],qualification_actual_ns=cost['qualification_actual_ns'],future_selected_jobs=8192 if keep else 0,realized_savings_ns=savings,future_overhead_ns=overhead,accounted_reuse_net_ns=savings-cost['qualification_actual_ns']-overhead,future_ratio_native=native_ratio,future_ratio_zlib=zlib_ratio);decisions.append(item);rows.append(item)
  for arm in ['base','unchanged','proposal']:
   for native in ['base','builtin']:rows.append(dict(kind='calibration_native_ratio',copy=copy,arm=arm,native='native-source'if native=='base'else'native-zlib',ratio=statistics.median(int(indexed['calibration',arm,i]['job_ns'])/int(indexed['oracle',native,i]['job_ns'])for i in range(32)),paired_jobs=32,method='median of 32 paired calibration job ratios; premeasured mixed packs'))
  for pack in ['uniform','source','delta']:
   blocks=[i for i in range(32)if indexed['calibration','base',i]['pack']==pack]
   rows.append(dict(kind='qualification_pack',copy=copy,pack=pack,blocks=len(blocks),original_wins=sum(groups['proposal'][i]*100<=groups['base'][i]*95 for i in blocks),unchanged_wins=sum(groups['proposal'][i]*100<=groups['unchanged'][i]*95 for i in blocks)))
  for stage,guest,items in [('calibration',cal,jobs)]+([('future',future,future_jobs)]if keep else[]):
   if gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()!=b'0'or table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('failed guest or clock')
   checks=table(guest/'checks.csv.gz')
   if len(checks)!=120 or any(j['expected']!=j['result']for j in checks):raise ValueError('CRC differential differs')
   boundaries+=len(checks);checked+=len(items)
   for j in items:
    pack=['uniform','uniform','source','delta'][(int(j['block'])+int(j['block'])//16)%4]
    if j['pack']!=pack or j['hash']!=facts[pack]['expected_hash']or int(j['index_bytes'])!=facts[pack]['index_bytes']or j['index_match']!='1':raise ValueError('actual job pack/output differs')
    compiled=j['role']!='oracle';version=3 if j['phase']=='proposal'else 2 if j['phase']=='unchanged'else 1
    if int(j['compiled'])!=compiled or int(j['version'])!=version:raise ValueError('actual provider differs')
    if compiled:requests+=int(j['commands']);calls+=int(j['calls'])
   for role,phase in sorted({(j['role'],j['phase'])for j in items}):
    for pack in ['uniform','source','delta']:
     group=[j for j in items if(j['role'],j['phase'],j['pack'])==(role,phase,pack)];values=[int(j['job_ns'])for j in group]
     rows.append(dict(kind='workload_price',copy=copy,stage=stage,role=role,phase=phase,pack=pack,jobs=len(group),mean_ns=sum(values)/len(values),median_ns=statistics.median(values),compiled_requests=sum(int(j['commands'])for j in group if j['compiled']=='1')))
 for pack,fact in facts.items():rows.extend(dict(kind='retained_pack',pack=pack,metric=k,value=v)for k,v in fact.items())
 counts=dict(actual_KVM_attempts=state['KVM_boots'],checked_Git_jobs=checked,CRC_boundaries=boundaries,compiled_requests=requests,compiled_CRC_API_calls=calls,proposal_calibration_jobs=32*len(decisions),proposal_future_jobs=proposal_future)
 rows.extend(dict(kind='proposal_count',metric=k,value=v)for k,v in counts.items());rows.extend(dict(kind='protocol',metric=k,value=v)for k,v in plan.items())
 if state['complete']and(len(decisions)!=2 or checked!=320+17408*sum(r['reuse_keep']for r in decisions)or state['KVM_boots']!=2+sum(r['reuse_keep']for r in decisions)):raise ValueError('completed population differs')
 def span(key,population=decisions,scale=1,fmt='.2f'):
  values=[float(r[key])/scale for r in population];return format(min(values),fmt)+'–'+format(max(values),fmt)
 outcome='Incomplete: '+' '.join(state.get('error',state['phase']).split())+'. '
 if state['complete']:
  outcome=f'Timing passes {sum(r["performance"]for r in decisions)}/2 and cost keeps {sum(r["reuse_keep"]for r in decisions)}/2 under the unchanged 5%/24-of32 and 8,192-job rules; projected credit {span("projected_credit_ns",scale=1e9)}s versus {span("decision_reuse_fee_ns",scale=1e9)}s fees. Realized savings {span("realized_savings_ns",scale=1e9)}s; bounded reuse net {span("accounted_reuse_net_ns",scale=1e9)}s. '
 kept=[r for r in decisions if r['reuse_keep']];audits=[r for r in rows if r['kind']=='observed_audit_ledger']
 if kept:outcome+=f'Selected future jobs cost {span("future_ratio_native",kept,fmt=".3f")}x native Linux-source/{span("future_ratio_zlib",kept,fmt=".3f")}x default zlib; including observed counterfactual/native audits, net {span("balance_after_observed_audits_ns",audits,1e9)}s. '
 text='The existing four-byte CRC component is conditionally reused by unmodified Git index-pack on a predeclared 50% uniform/25% source/25% delta job mix from retained, previously measured packs. '+outcome+f'{state["KVM_boots"]} KVM attempts check {checked:,} exact Git outputs/{boundaries} CRC boundaries and {requests:,} compiled requests; {proposal_future:,} proposal future jobs. Every comparison shares one pack; rotating each 16-job group also balances native audits at 50/25/25. Current preparation, qualification, selection and rollout overhead are charged; historical {plan["historical_charge_ns"]/1e9:,.1f}s remains unpaid, and harness construction/reporting/billing stay unpriced. No new source proposal or full agent payback claim. Shared host, HPET, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
