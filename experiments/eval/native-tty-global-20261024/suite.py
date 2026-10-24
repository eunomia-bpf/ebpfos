#!/usr/bin/env python3
"""One command: build, smoke, reverse backend order, extract and audit."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RUN_OUT=None
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--image-build',type=Path,help='reuse a completed owned comparison build');p.add_argument('--build-record',type=Path,action='append',default=[],help='its retained raw build receipts');p.add_argument('--jobs',type=int,default=8);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();
 global RUN_OUT
 RUN_OUT=r
 w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,cwd=ROOT,capture_output=True);(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(r/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,returncode=q.returncode)).encode()));q.check_returncode()
 builds=list(a.build_record)
 if a.image_build:
  if not builds:p.error('--image-build requires its --build-record')
  image=a.image_build.resolve()
 else:
  image=w/'image-build';builds=[r/'image-build'];run('image-build',[sys.executable,HERE/'build.py','--work',image,'--out',builds[0],'--jobs',a.jobs])
 runs=[]
 for label,cycles,repeats,reverse in [('smoke',0,1,False),('priced-native-first',8,128,False),('priced-livepatch-first',8,128,True)]:
  raw=r/label;runs.append(raw);args=[sys.executable,HERE/'run.py','--work',w/label,'--out',raw,'--image-build',image,'--cycles',cycles,'--repeats',repeats]
  if reverse:args.append('--livepatch-first')
  run(label,args)
 args=[sys.executable,HERE/'report.py','--out',r/'analysis']
 for raw in builds:args+=['--build',raw]
 for raw in runs:args+=['--run',raw]
 run('report',args);run('audit',[sys.executable,HERE/'audit.py','--report',r/'analysis/results.csv'])
 print(r/'analysis/analysis.md')
if __name__=='__main__':
 start=time.monotonic_ns();rc=1
 try:main();rc=0
 finally:
  if RUN_OUT is not None:
   RUN_OUT.mkdir(parents=True,exist_ok=True);(RUN_OUT/'suite-exit.json.gz').write_bytes(gzip.compress(json.dumps(dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start)).encode()))
