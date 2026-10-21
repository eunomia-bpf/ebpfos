#!/usr/bin/env python3
"""Re-read measured resident CRC costs at every512-job prefix, without new guests."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-resident-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic()
 plan=dict(source_run=str(a.source_run.resolve()),prefix_stride=512,new_KVM_boots=0,scope='post-hoc accounting of completed8192-job experiment; charge all measured future non-job wall overhead at every prefix; no new agent decision or extrapolation')
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,str(HERE/'report.py'),str(out)]
 if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
 r=subprocess.run(argv,cwd=ROOT,capture_output=True);(out/'run.log.gz').write_bytes(gzip.compress(r.stdout+r.stderr));(out/'clock.json.gz').write_bytes(gzip.compress(json.dumps(dict(seconds=time.monotonic()-started,returncode=r.returncode,new_KVM_boots=0)).encode()));print(r.stdout.decode(),end='');r.check_returncode()
if __name__=='__main__':main()
