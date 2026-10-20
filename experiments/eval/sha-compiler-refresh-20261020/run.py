#!/usr/bin/env python3
"""Recompile the fixed SHA components, then price six complete OpenSSL job sizes."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True);p.add_argument('--previous-run',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();receipts=[]
 plan=dict(compiler=str(a.compiler.resolve()),previous_run=str(a.previous_run.resolve())if a.previous_run else None,reference_build=str(ROOT/'results/wk-openssl-batch-20261020-03'),reference_prices=str(ROOT/'results/wk-openssl-size-curve-20261020-02'),scope='same original SHA source and component wrappers; full current lowering pipeline; six sizes, no new search or retention decision')
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic();log=out/(label+'.log')
  with log.open('wb')as stream:r=subprocess.run(argv,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
  log.with_suffix('.log.gz').write_bytes(gzip.compress(log.read_bytes()));log.unlink();receipts.append(dict(stage=label,command=argv,returncode=r.returncode,seconds=time.monotonic()-before));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(receipts).encode()));print(label+' rc='+str(r.returncode),flush=True);return r.returncode
 build=[sys.executable,str(HERE.parent/'openssl-batch-20261020/run.py'),'--out',str(out/'build'),'--compiler',str(a.compiler.resolve()),'--source-ir',str(Path(plan['reference_build'])/'source.bc.gz'),'--build-only']
 rc=command('build',build)
 if not rc:rc=command('prices',[sys.executable,str(HERE.parent/'openssl-stream-20261020/run.py'),'--out',str(out/'prices'),'--source-run',str(out/'build'),'--protocol','size-curve','--report-dir',str(ROOT/'.build/wk-whole-kernel/sha-refresh-derived'/out.name)])
 (out/'clock.json.gz').write_bytes(gzip.compress(json.dumps(dict(seconds=time.monotonic()-started,returncode=rc)).encode()))
 argv=[sys.executable,str(HERE/'report.py'),str(out)]
 if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
 subprocess.run(argv,cwd=ROOT,check=True)
if __name__=='__main__':main()
