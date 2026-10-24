#!/usr/bin/env python3
"""One command rebuilds, checks source, runs both backend orders and audits."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=8);p.add_argument('--priced-repeats',type=int,default=16);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);w.mkdir(parents=True,exist_ok=True);start=time.monotonic_ns();rc=1
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,cwd=ROOT,capture_output=True);(r/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,returncode=q.returncode)).encode()));(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode()
 try:
  run('image-build',[sys.executable,HERE/'build.py','--work',w/'image-build','--out',r/'image-build','--jobs',a.jobs]);run('preflight',[sys.executable,HERE/'preflight.py','--work',w/'preflight','--out',r/'preflight','--image-build',w/'image-build']);runs=[]
  for label,repeats,cases,cycles,reverse in [('smoke',1,8,0,False),('priced-native-first',a.priced_repeats,32,8,False),('priced-livepatch-first',a.priced_repeats,32,8,True)]:
   runs.append(r/label);args=[sys.executable,HERE/'run.py','--work',w/label,'--out',r/label,'--image-build',w/'image-build','--build-raw',r/'image-build','--preflight',r/'preflight','--repeats',repeats,'--cases',cases,'--cycles',cycles]
   if reverse:args.append('--livepatch-first')
   run(label,args)
  args=[sys.executable,HERE/'report.py','--build',r/'image-build','--preflight',r/'preflight','--out',r/'analysis']
  for path in runs:args+=['--run',path]
  run('report',args);run('audit',[sys.executable,HERE/'audit.py','--report',r/'analysis/results.csv']);rc=0
 finally:(r/'suite-exit.json.gz').write_bytes(gzip.compress(json.dumps(dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start)).encode()))
if __name__=='__main__':main()
