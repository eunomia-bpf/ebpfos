#!/usr/bin/env python3
"""Rank retained concurrent costs without pooling function or guest populations."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-rq2-current-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();source=a.source_run.resolve();(out/'source.csv.gz').write_bytes((source/'report.csv.gz').read_bytes());plan=dict(source_run=str(source),selected_before_derivation_ns=time.time_ns(),functions=27,calls_per_request=1024,requests_per_worker=128,workers=[1,2,4],loaded_instances=6,threshold_percent=[10,25,50],clock='hpet',new_KVM_boots=0,scope='one summary per function/worker population; six existing loaded instances stay separate; qualify only when every reported instance statistic meets the threshold; no pooled timings, interpolated counts, confidence bounds or agent credit');(out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 command=[sys.executable,HERE/'report.py',out]
 if a.report_dir:command+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(list(map(str,command)),cwd=ROOT,check=True)
if __name__=='__main__':main()
