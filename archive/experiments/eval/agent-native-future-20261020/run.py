#!/usr/bin/env python3
"""Run charged component evolution and record both native future controls."""
import argparse,datetime,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,data):path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03');p.add_argument('--candidate-run',type=Path,default=ROOT/'results/wk-sha-owned-inline-20261020-01');p.add_argument('--search-run',type=Path,default=ROOT/'results/wk-agent-sha-cost-20261020-01');p.add_argument('--episode-start',help='first observed UTC clock of this evaluation episode');a=p.parse_args()
 out=a.out.resolve();out.mkdir();start=datetime.datetime.fromisoformat(a.episode_start).timestamp()if a.episode_start else time.time()
 for name in ['run.py','report.py','control.cpp']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 earlier=json.loads(gzip.decompress((a.search_run.resolve()/'search-cost.json.gz').read_bytes()))
 current=int((time.time()-start)*1e9);packed(out/'search-cost.json.gz',json.dumps(dict(ns=earlier['ns']+current,earlier_ns=earlier['ns'],current_ns=current,scope='retained SHA-policy search walltime plus this observed evaluation authoring/preparation prefix; no guessed historical costs')).encode())
 command=[sys.executable,str(HERE.parent/'openssl-stream-20261020/run.py'),'--protocol','default-future','--out',str(out/'episode'),'--source-run',str(a.source_run.resolve()),'--candidate-run',str(a.candidate_run.resolve()),'--search-cost',str(out/'search-cost.json.gz'),'--report-dir',str(HERE)]
 log=out/'episode.log'
 with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
 packed(out/'episode.log.gz',log.read_bytes());log.unlink();packed(out/'clock.json.gz',json.dumps(dict(elapsed_seconds=time.time()-start,returncode=result.returncode)).encode())
 if result.returncode:raise SystemExit('future-control episode failed; raw output retained')
if __name__=='__main__':main()
