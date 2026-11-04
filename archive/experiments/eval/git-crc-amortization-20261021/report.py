#!/usr/bin/env python3
"""Reconcile observed prefix savings, native costs and both carried cost ledgers."""
import argparse,csv,gzip,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;plan=record(raw/'plan.json.gz');source=Path(plan['source_run']);prior=record(source/'plan.json.gz');horizon=prior['future_jobs'];rows=[];thresholds=[];endpoints=[]
 # Recount the completed KVM experiment, including outputs, versions, manager state and order.
 derived=ROOT/'.build/wk-whole-kernel/crc-amortization-source-reader'/raw.name
 retained={name:gzip.decompress((source/('report.csv.gz'if name=='results.csv'else'analysis.md.gz')).read_bytes())for name in ['analysis.md','results.csv']}
 replay=subprocess.run([sys.executable,HERE.parent/'git-crc-resident-20261021/report.py',source,'--report-dir',derived],cwd=ROOT,capture_output=True);(raw/'source-reader.log.gz').write_bytes(gzip.compress(replay.stdout+replay.stderr));replay.check_returncode()
 for name in ['analysis.md','results.csv']:
  if(derived/name).read_bytes()!=retained[name]:raise ValueError('fresh source reader differs from retained report')
 decisions={(r['case'],int(r['copy'])):r for r in table(source/'report.csv.gz')if r['kind']=='decision'}
 for case in prior['cases']:
  for copy in [1,2]:
   jobs=table(source/f'{case}-future-{copy}/jobs.csv.gz');cost=record(source/f'{case}-{copy}/costs.json.gz');d=decisions[case,copy];keep=int(d['reuse_keep']);by_role={role:{int(r['block']):int(r['job_ns'])for r in jobs if r['role']==role}for role in ['reference','selected']};overhead=cost['future_wall_ns']-sum(int(r['job_ns'])for r in jobs);fee=cost['qualification_actual_ns']+overhead
   savings=[0];reference=[0];selected=[0]
   for block in range(horizon):
    a,b=by_role['reference'][block],by_role['selected'][block];reference.append(reference[-1]+a);selected.append(selected[-1]+b);savings.append(savings[-1]+(a-b if keep else 0))
   balances=[v-fee for v in savings];last_nonpositive=max((i for i,v in enumerate(balances)if v<=0),default=-1);positive_from=last_nonpositive+1 if last_nonpositive<horizon else''
   if balances[-1]!=int(d['accounted_reuse_net_ns'])or savings[-1]!=int(d['realized_savings_ns']):raise ValueError('prefix endpoint differs from published fee ledger')
   points=sorted(set(range(0,horizon+1,plan['prefix_stride']))|{horizon}|({positive_from-1,positive_from}if positive_from!=''else set()))
   for n in points:
    oracle=[r for r in jobs if r['role']=='oracle'and int(r['block'])<n];native_time=sum(int(r['job_ns'])for r in oracle)
    # The entire completed rollout overhead is charged even to short prefixes.
    rows.append(dict(kind='prefix_ledger',case=case,copy=copy,jobs=n,original_ns=reference[n],selected_ns=selected[n],gain_percent=100*(1-selected[n]/reference[n])if n else'',credited_savings_ns=savings[n],qualification_ns=cost['qualification_actual_ns'],full_rollout_overhead_ns=overhead,reuse_balance_ns=balances[n],carried_authoring_ns=prior['historical_charge_ns'],balance_after_authoring_ns=balances[n]-prior['historical_charge_ns'],timed_reference_audit_ns=reference[n],timed_native_audit_ns=native_time,balance_after_observed_audits_ns=balances[n]-reference[n]-native_time,scope='completed-run prefix accounting; all8192-job non-job wall overhead charged up front; timed reference/native research audit work separate'))
    for phase in ['base','builtin']:
     audit=[r for r in oracle if r['phase']==phase];native=sum(int(r['job_ns'])for r in audit);bpf=sum(by_role['selected'][int(r['block'])]for r in audit);base=sum(by_role['reference'][int(r['block'])]for r in audit)
     if audit:rows.append(dict(kind='native_prefix',case=case,copy=copy,jobs=n,native_mode='source'if phase=='base'else'zlib',audited_jobs=len(audit),native_ns=native,selected_ns=bpf,original_ns=base,selected_ratio_native=bpf/native,original_ratio_native=base/native,scope='same audit job indices, one every16jobs; native audits precede compiled pair, native order alternates; aggregate job time ratio, not balanced four-arm timing'))
   rows.append(dict(kind='summary',case=case,copy=copy,positive_through8192_from_jobs=positive_from,full_reuse_fee_ns=fee,final_reuse_balance_ns=balances[-1],final_balance_after_authoring_ns=balances[-1]-prior['historical_charge_ns'],reuse_keep=keep,history_keep=d['history_keep']))
   thresholds.append(positive_from);endpoints.append(balances[-1])
 counts={r['metric']:r['value']for r in table(source/'report.csv.gz')if r['kind']=='count'}
 for metric,value in [('new_KVM_boots',0),('reused_KVM_boots',counts['KVM_boots']),('checked_Git_jobs',counts['checked_Git_jobs']),('CRC_boundaries',counts['CRC_boundaries']),('horizon_jobs',horizon),('prefix_stride',plan['prefix_stride'])]:rows.append(dict(kind='count',metric=metric,value=value))
 audit_balances=[int(r['balance_after_observed_audits_ns'])for r in rows if r['kind']=='prefix_ledger'and r['jobs']==horizon]
 positive=[v for v in thresholds if v!=''];crossing=f'balances stay positive from {min(positive):,}–{max(positive):,} jobs through the observed endpoint in {len(positive)}/{len(thresholds)} copies'if positive else'no observed prefix covers reuse costs'
 text=f'Post-hoc accounting of the completed resident CRC experiment: charging the entire measured 8,192-job rollout overhead plus qualification at every prefix, {crossing}, ending at {min(endpoints)/1e9:+.2f} to {max(endpoints)/1e9:+.2f}s. Charging timed reference/native research jobs as well leaves {min(audit_balances)/1e9:.2f} to {max(audit_balances)/1e9:.2f}s. CSV gives every 512-job prefix, exact crossings and native-source/zlib audit ratios. The original {prior["historical_charge_ns"]/1e9:,.1f}s authoring charge remains unpaid; earlier trials, harness construction, reporting and billing remain unpriced. No new decision, horizon choice, extrapolation or KVM run: four existing guests checked {int(counts["checked_Git_jobs"]):,} exact Git jobs and {counts["CRC_boundaries"]} CRC boundaries. Fixed uniform 2MiB pack, shared host and canonical generic verifier extensions; native audits precede compiled pairs, so their ratios are descriptive. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`, reused `{source.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
