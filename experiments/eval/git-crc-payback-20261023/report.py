#!/usr/bin/env python3
"""Retrospective completed-prefix balances; no future-job extrapolation."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def payload(rows):
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for x in rows for k in x)),lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()
def report(raw,dest=HERE):
 dest.mkdir(parents=True,exist_ok=True);inputs=raw/'inputs';rows=[];summaries=[];native=inputs/'native';nr=table(native/'report.csv.gz');nc={x['metric']:int(x['value'])for x in nr if x['kind']=='cost'};native_overhead=nc['shared_preparation_ns']+nc['whole_study_archive_readback_remainder_ns']
 for pair,label in [(1,'first'),(2,'second')]:
  source=inputs/label;retained=table(source/'report.csv.gz');cost={x['metric']:int(x['value'])for x in retained if x['kind']=='cost'};agent=[x for x in table(source/'copy-1-agent/batches.csv.gz')if x['role']=='selected'];control=[x for x in table(source/'copy-1-control/batches.csv.gz')if x['role']=='selected'];agent_fixed=cost['standalone_agent_ns']-sum(int(x['batch_ns'])for x in agent)
  for ref in ['compiled-control','native-original','native-candidate']:
   if ref=='compiled-control':reference=control;fixed=cost['standalone_control_ns']-sum(int(x['batch_ns'])for x in control)
   else:
    native_label=f'copy-{pair}-{ref}';reference=table(native/native_label/'batches.csv.gz');fixed=native_overhead+record(native/(native_label+'-elapsed.json.gz'))['ns']-sum(int(x['batch_ns'])for x in reference)
   assert len(agent)==len(reference)==512 and agent_fixed>=0 and fixed>=0
   ca=cr=0;curve=[]
   for block,(a,b)in enumerate(zip(agent,reference)):
    ca+=int(a['batch_ns']);cr+=int(b['batch_ns']);balance=fixed+cr-agent_fixed-ca;row=dict(kind='prefix',pair=pair,reference=ref,algorithm_matched=int(ref=='native-candidate'),batch=block+1,jobs=32*(block+1),compiled_production_ns=ca,reference_production_ns=cr,compiled_nonproduction_ns=agent_fixed,reference_nonproduction_ns=fixed,compiled_charged_ns=agent_fixed+ca,reference_charged_ns=fixed+cr,balance_ns=balance,charged_ratio=(agent_fixed+ca)/(fixed+cr));rows.append(row);curve.append(row)
   first=next((x['jobs']for x in curve if x['balance_ns']>0),0);last_bad=max((i for i,x in enumerate(curve)if x['balance_ns']<=0),default=-1);permanent=curve[last_bad+1]['jobs']if last_bad+1<len(curve)else 0
   summary=dict(kind='summary',pair=pair,reference=ref,algorithm_matched=int(ref=='native-candidate'),first_positive_jobs=first,permanent_positive_jobs=permanent,positive_prefixes=sum(x['balance_ns']>0 for x in curve),final_balance_ns=curve[-1]['balance_ns'],final_charged_ratio=curve[-1]['charged_ratio']);rows.append(summary);summaries.append(summary)
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in dict(retained_KVM_guests=8,actual_new_KVM_attempts=0,completed_production_batches=4096,completed_production_outputs=131072,prefix_rows=3072,new_agent_decisions=0,new_savings_credit_ns=0).items())
 controls=[x for x in summaries if x['reference']=='compiled-control'];natives=[x for x in summaries if x['reference']=='native-candidate'];orig=[x for x in summaries if x['reference']=='native-original']
 assert all(x['positive_prefixes']==0 for x in natives+orig)
 text=(f"Re-reading eight completed eight-vCPU KVM guests, both 32-caller Git agent pairs first repay their charged costs after {min(x['first_positive_jobs']for x in controls):,}–{max(x['first_positive_jobs']for x in controls):,} completed jobs and remain positive from {min(x['permanent_positive_jobs']for x in controls):,}–{max(x['permanent_positive_jobs']for x in controls):,} jobs through the measured 16,384-job future. Final savings remain {min(x['final_balance_ns']for x in controls)/1e9:.3f}–{max(x['final_balance_ns']for x in controls)/1e9:.3f} s against unchanged compiled controls. Neither pair repays costs against preselected native-candidate or native-original references in any recorded prefix; final matched agent/native-candidate cost is {min(x['final_charged_ratio']for x in natives):.3f}–{max(x['final_charged_ratio']for x in natives):.3f}×. Each arm’s entire measured nonproduction cost is charged before its first batch; this accounting curve is not an early-stop execution time. Native standalone references conservatively include whole-study archive/readback costs and are nonadditive; original-algorithm comparisons are mismatched. Sequential guests, retained previously measured inputs and native-only child CPU counters prevent causal overhead attribution. All endpoints reconcile to prior standalone costs. No new KVM, decision, coverage, savings credit, isolated call price or extrapolated break-even. Compiled runs use generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `results/{raw.name}/`, snapshots cite their original runs.\n")
 text=text.rstrip()+" Initial host snapshot-path failure retained in `results/wk-git-crc-payback-20261023-01/`; repaired readback only.\n"
 data=payload(rows);assert len(data)<=1_000_000;(dest/'results.csv').write_bytes(data);(dest/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress(data));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
