#!/usr/bin/env python3
"""Extract tested batching thresholds from the existing controlled TSC cohort; no KVM."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-tsc-cohort-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();(out/'source.csv.gz').write_bytes((a.source_run/'report.csv.gz').read_bytes());(out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(dict(source_run=str(a.source_run.resolve()),selected_before_derivation_ns=time.time_ns(),new_KVM_boots=0,scope='reported full-request medians for six loaded instances/function; smallest tested positive count whose own and all later tested ratios meet the threshold; no interpolation, extrapolation or new coverage')).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
if __name__=='__main__':main()
