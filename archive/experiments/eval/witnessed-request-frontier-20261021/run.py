#!/usr/bin/env python3
"""Derive tested request thresholds from the frozen current RQ2 curve sources."""
import argparse,csv,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
LABELS=['tsc','inode','vm','anon_scale','name_scale','vm_tsc','fault_space']
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-rq2-current-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();source=a.source_run.resolve();plan=dict(source_run=str(source),selected_before_derivation_ns=time.time_ns(),labels=LABELS,counts=[0,1,16,64,256,1024,4096,16384],threshold_percent=[10,25,50],copies=[1,2],arms=['compiled-a','compiled-b','compiled-c'],scope='separate function/clock/source populations; complete means six loaded instances; incomplete observed copies remain diagnostic; first tested positive count meeting each threshold at itself and every later tested count; no interpolation, extrapolation or request bound',new_KVM_boots=0,new_agent_credit_ns=0);(out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for label in LABELS:(out/(label+'.csv.gz')).write_bytes((source/(label+'.csv.gz')).read_bytes())
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
if __name__=='__main__':main()
