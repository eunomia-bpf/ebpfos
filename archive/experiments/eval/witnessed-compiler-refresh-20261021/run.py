#!/usr/bin/env python3
"""Remeasure all twenty priced recipes under the stable refreshed compiler."""
import argparse,gzip,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--baseline-run',type=Path,default=ROOT/'results/wk-witnessed-linked-cohort-20261021-01');p.add_argument('--frontier-run',type=Path,default=ROOT/'results/wk-witnessed-linked-frontier-20261021-01');p.add_argument('--jobs',type=int,default=4);p.add_argument('--report-dir',type=Path);a=p.parse_args()
 command=[sys.executable,HERE.parent/'witnessed-linked-cohort-20261021/run.py','--out',a.out.resolve(),'--compiler',a.compiler.resolve(),'--baseline-run',a.baseline_run.resolve(),'--frontier-run',a.frontier_run.resolve(),'--jobs',str(a.jobs),'--report-dir',a.report_dir.resolve()if a.report_dir else HERE]
 result=subprocess.run(command,cwd=ROOT)
 if a.out.exists():(a.out/'refresh-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
