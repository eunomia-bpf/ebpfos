#!/usr/bin/env python3
"""Repeat the existing CRC agent decision through the frozen evaluation compiler."""
import argparse,gzip,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-linked-bodies-20261021-01/compiler-snapshot');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-agent-20261020-07');p.add_argument('--reference-run',type=Path,default=ROOT/'results/wk-compiler-refresh-20261020-01/application');p.add_argument('--report-dir',type=Path);a=p.parse_args()
 command=[sys.executable,str(HERE.parent/'git-crc-latest-agent-20261020/run.py'),'--out',str(a.out.resolve()),'--compiler',str(a.compiler.resolve()),'--source-run',str(a.source_run.resolve()),'--reference-run',str(a.reference_run.resolve()),'--report-dir',str(ROOT/'.build/wk-whole-kernel/frozen-crc-child'/a.out.name)]
 result=subprocess.run(command,cwd=ROOT)
 if a.out.exists():
  (a.out/'frozen-rerun.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
  report=[sys.executable,str(HERE/'report.py'),str(a.out.resolve())]
  if a.report_dir:report+=['--report-dir',str(a.report_dir.resolve())]
  subprocess.run(report,cwd=ROOT,check=True)
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
