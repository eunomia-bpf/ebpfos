#!/usr/bin/env python3
"""Retry the fixed bprm recipe after the required/non-null trusted-contract change."""
import argparse,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path);p.add_argument('--prior-run',type=Path,default=ROOT/'results/wk-witnessed-linked-bodies-20261021-04');p.add_argument('--baseline-priced-names',type=int,default=20);p.add_argument('--report-dir',type=Path);a=p.parse_args();destination=a.report_dir.resolve()if a.report_dir else HERE
 command=[sys.executable,HERE.parent/'witnessed-linked-bodies-20261021/run.py','--out',a.out.resolve(),'--prior-run',a.prior_run.resolve(),'--baseline-priced-names',str(a.baseline_priced_names),'--compose-ir','--report-dir',destination]
 if a.compiler:command+=['--compiler',a.compiler.resolve()]
 result=subprocess.run(command,cwd=ROOT);subprocess.run([sys.executable,HERE/'report.py',a.out.resolve(),'--report-dir',destination],cwd=ROOT,check=True);raise SystemExit(result.returncode)
if __name__=='__main__':main()
