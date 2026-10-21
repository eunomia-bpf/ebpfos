#!/usr/bin/env python3
"""Recheck the unchanged bprm witness after required typed-object contracts change."""
import argparse,gzip,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path);p.add_argument('--prior-run',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02');p.add_argument('--report-dir',type=Path);a=p.parse_args();command=[sys.executable,HERE.parent/'witnessed-linked-bodies-20261021/run.py','--out',a.out.resolve(),'--prior-run',a.prior_run.resolve(),'--baseline-priced-names','20','--compose-ir','--report-dir',ROOT/'.build/wk-whole-kernel/required-object-child'/a.out.name]
 if a.compiler:command+=['--compiler',a.compiler.resolve()]
 result=subprocess.run(command,cwd=ROOT)
 if a.out.exists():
  (a.out/'required-object-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));argv=[sys.executable,HERE/'report.py',a.out.resolve()]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
