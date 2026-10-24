#!/usr/bin/env python3
"""Independently recompute all prefix costs and completed-run endpoints."""
import argparse,csv,gzip,io,json,math
from pathlib import Path
def rec(p):return json.loads(gzip.decompress(p.read_bytes()))
def read(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report):
 rows=read(report);inputs=raw/'inputs';native=inputs/'native';nr=read(native/'report.csv.gz');np=rec(native/'preparation.json.gz')['ns'];nclosed=rec(native/'supervisor-exit.json.gz')['elapsed_ns']+rec(native/'initial-readback-clock.json.gz')['ns'];nlabels=[x['label']for x in rec(native/'plan.json.gz')['cases']];nguest={s:rec(native/(s+'-elapsed.json.gz'))['ns']for s in nlabels};nremainder=nclosed-np-sum(nguest.values());assert nremainder>=0;numeric=0;outputs=0
 for label,boots in [('first',2),('second',2),('native',4)]:
  p=inputs/label;assert rec(p/'state.json.gz')['complete']and rec(p/'state.json.gz')['KVM_boots']==boots;assert rec(p/'supervisor-exit.json.gz')['returncode']==0;assert rec(p/'plan.json.gz')['future_jobs']==16384 and rec(p/'plan.json.gz')['callers']==32
 for pair,label in [(1,'first'),(2,'second')]:
  p=inputs/label;prep=rec(p/'preparation.json.gz');ag=rec(p/'copy-1-agent-elapsed.json.gz')['ns'];cg=rec(p/'copy-1-control-elapsed.json.gz')['ns'];closed=rec(p/'supervisor-exit.json.gz')['elapsed_ns']+rec(p/'initial-readback-clock.json.gz')['ns'];remainder=closed-prep['shared_ns']-prep['agent_extra_ns']-ag-cg;assert remainder>=0
  afull=prep['shared_ns']+prep['agent_extra_ns']+ag+remainder;cfull=prep['shared_ns']+cg;art=read(p/'report.csv.gz');saved={x['metric']:int(x['value'])for x in art if x['kind']=='cost'};assert afull==saved['standalone_agent_ns']and cfull==saved['standalone_control_ns'];assert next(x for x in art if x['kind']=='decision')['keep_reuse']=='1'
  agent=[x for x in read(p/'copy-1-agent/batches.csv.gz')if x['role']=='selected'];control=read(p/'copy-1-control/batches.csv.gz');assert len(agent)==len(control)==512;ap=[int(x['batch_ns'])for x in agent];outputs+=32768
  for reference in ['compiled-control','native-original','native-candidate']:
   if reference=='compiled-control':refrows=control;rfull=cfull
   else:
    n=f'copy-{pair}-{reference}';refrows=read(native/n/'batches.csv.gz');rfull=np+nremainder+nguest[n];outputs+=16384
   assert len(refrows)==512 and all(int(x['jobs'])==32 and int(x['block'])==i and int(x['batch_ns'])>0 for i,x in enumerate(refrows));assert all(int(x['jobs'])==32 and int(x['block'])==i and x['phase']=='proposal'for i,x in enumerate(agent));rp=[int(x['batch_ns'])for x in refrows];afixed=afull-sum(ap);rfixed=rfull-sum(rp);assert min(afixed,rfixed)>=0;expected=[]
   actual=[x for x in rows if x['kind']=='prefix'and x['pair']==str(pair)and x['reference']==reference];assert len(actual)==512;ac=rc=0
   for i,row in enumerate(actual):
    ac+=ap[i];rc+=rp[i];balance=rfixed+rc-afixed-ac;expected.append(balance);fields=dict(batch=i+1,jobs=32*(i+1),compiled_production_ns=ac,reference_production_ns=rc,compiled_nonproduction_ns=afixed,reference_nonproduction_ns=rfixed,compiled_charged_ns=afixed+ac,reference_charged_ns=rfixed+rc,balance_ns=balance,algorithm_matched=int(reference=='native-candidate'))
    for k,v in fields.items():assert int(row[k])==v,(pair,reference,i,k);numeric+=1
    assert math.isclose(float(row['charged_ratio']),(afixed+ac)/(rfixed+rc),rel_tol=2e-12);numeric+=1
   summary=[x for x in rows if x['kind']=='summary'and x['pair']==str(pair)and x['reference']==reference];assert len(summary)==1;row=summary[0];first=next((32*(i+1)for i,x in enumerate(expected)if x>0),0);nonpositive=[i for i,x in enumerate(expected)if x<=0];last=max(nonpositive,default=-1);permanent=32*(last+2)if last<511 else 0
   for k,v in dict(first_positive_jobs=first,permanent_positive_jobs=permanent,positive_prefixes=sum(x>0 for x in expected),final_balance_ns=rfull-afull,algorithm_matched=int(reference=='native-candidate')).items():assert int(row[k])==v;numeric+=1
   assert math.isclose(float(row['final_charged_ratio']),afull/rfull,rel_tol=2e-12);numeric+=1
   if reference=='compiled-control':assert expected[-1]==saved['standalone_control_minus_agent_ns']
   else:
    original=next(x for x in nr if x['kind']=='comparison'and x['copy']==str(pair)and x['algorithm']==reference and x['compiled_mode']=='agent');assert afull==int(original['compiled_standalone_ns'])and rfull==int(original['native_standalone_ns'])and expected[-1]==-int(original['full_excess_ns'])
 counts={x['metric']:int(x['value'])for x in rows if x['kind']=='count'};assert counts==dict(retained_KVM_guests=8,actual_new_KVM_attempts=0,completed_production_batches=4096,completed_production_outputs=outputs,prefix_rows=3072,new_agent_decisions=0,new_savings_credit_ns=0);assert len(rows)==3085
 proof=dict(**counts,numeric_fields_checked=numeric,independent_endpoint_costs=6,old_reports_rewritten=False);(raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();audit(a.raw.absolute(),a.report)
