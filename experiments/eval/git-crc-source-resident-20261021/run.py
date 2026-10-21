#!/usr/bin/env python3
"""Run the fixed resident CRC decision and horizon on the preselected source pack."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--uniform-run',type=Path,default=ROOT/'results/wk-git-crc-resident-refresh-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args()
 result=subprocess.run([sys.executable,HERE.parent/'git-crc-resident-20261021/run.py','--out',a.out.resolve(),'--source-run',a.source_run.resolve(),'--fixtures',a.fixtures.resolve(),'--case','source','--report-dir',ROOT/'.build/wk-whole-kernel/source-resident-child'/a.out.name],cwd=ROOT)
 if a.out.exists():
  (a.out/'source-resident-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));(a.out/'prior-uniform.csv.gz').write_bytes((a.uniform_run/'report.csv.gz').read_bytes());(a.out/'comparison-context.json.gz').write_bytes(gzip.compress(json.dumps(dict(prior_uniform_run=str(a.uniform_run.resolve()))).encode()));argv=[sys.executable,HERE/'report.py',a.out.resolve()]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
