#!/usr/bin/env python3
"""Compare fixed LLVM policies using real hook-free linked SHA replacements."""
import argparse,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03')
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z')
 p.add_argument('--levels',nargs='+',choices=['O1','O2','O3','Os','Oz'],default=['O1','O2','Os','Oz'])
 p.add_argument('--episode-start',type=float,help='observed UTC epoch at beginning of this agent continuation')
 a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();episode=a.episode_start or time.time()
 plan=dict(levels=a.levels,repeats=2,source_run=str(a.source_run.resolve()),compiler=str(a.compiler.resolve()),episode_started_unix=episode,runner_started_unix=time.time(),scope='two independently booted compiled-only exploratory probes per policy; no native or future-benefit decision; source boundaries and loop-unroll prohibition preserved')
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan,indent=2).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 receipts=[]
 for level in a.levels:
  command=[sys.executable,str(HERE.parent/'sha-no-unroll-20261020/run.py'),'--out',str(out/level),'--source-run',str(a.source_run.resolve()),'--compiler',str(a.compiler.resolve()),'--optimization',level,'--repeats','2','--report-dir',str(out/level)]
  begin=time.monotonic();result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,cwd=ROOT)
  (out/(level+'.log.gz')).write_bytes(gzip.compress(result.stdout))
  receipts.append(dict(policy=level,command=command,returncode=result.returncode,seconds=time.monotonic()-begin))
  (out/'orchestration.json.gz').write_bytes(gzip.compress(json.dumps(receipts,indent=2).encode()))
  print(level+' finished rc='+str(result.returncode),flush=True)
 (out/'clock.json.gz').write_bytes(gzip.compress(json.dumps(dict(runner_seconds=time.monotonic()-started,episode_wall_seconds=time.time()-episode,scope='runner includes restoration, compilation, controller build, all eight guest transports, evidence packing; episode additionally includes this continuation before runner start; no token/currency measurement')).encode()))
 spec=importlib.util.spec_from_file_location('wk_policy_report',HERE/'report.py');report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report);report.report(out)
if __name__=='__main__':main()
