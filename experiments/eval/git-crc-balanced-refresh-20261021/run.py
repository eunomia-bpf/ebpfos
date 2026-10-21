#!/usr/bin/env python3
"""Balance the frozen compiler's existing CRC bytes against both native controls."""
import argparse,gzip,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--resident-run',type=Path,default=ROOT/'results/wk-git-crc-resident-20261021-01');p.add_argument('--prior-run',type=Path,default=ROOT/'results/wk-git-crc-balanced-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir()
 (out/'prior-balanced.csv.gz').write_bytes((a.prior_run/'report.csv.gz').read_bytes());(out/'refresh-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 result=subprocess.run([sys.executable,HERE.parent/'git-crc-balanced-20261021/run.py','--out',out,'--source-run',a.source_run.resolve(),'--fixtures',a.fixtures.resolve(),'--resident-run',a.resident_run.resolve(),'--report-dir',ROOT/'.build/wk-whole-kernel/balanced-refresh-child'/out.name],cwd=ROOT)
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(argv,cwd=ROOT,check=True);raise SystemExit(result.returncode)
if __name__=='__main__':main()
