#!/usr/bin/env python3
"""Rerun two fixed witnessed fixtures using freshly frozen compiler passes."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler-run',type=Path);p.add_argument('--jobs',type=int,default=8);p.add_argument('--prior-attempt',type=Path,action='append',default=[]);p.add_argument('--resume-after-fixtures',action='store_true',help='continue completed baud/table fixtures with the application study');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=a.resume_after_fixtures);compiler=a.compiler_run.resolve()if a.compiler_run else out/'compiler';started=time.monotonic()
 def command(label,argv):
  log=out/(label+'.log')
  with log.open('wb')as stream:result=subprocess.run(argv,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
  log.with_suffix('.log.gz').write_bytes(gzip.compress(log.read_bytes()));log.unlink();result.check_returncode()
 if not a.compiler_run and not a.resume_after_fixtures:command('compiler',[sys.executable,str(HERE.parent/'snapshot-compiler.py'),'--out',str(compiler),'--jobs',str(a.jobs)])
 plan=dict(compiler_run=str(compiler),baseline_compiler=str(ROOT/'results/wk-20261020T191837Z'),prior_attempts=[str(p.resolve())for p in a.prior_attempt],scope='fixed original Linux bodies and existing owned-input recipes; fresh compiler artifacts; separate copies, no isolated compiler speed attribution')
 if not a.resume_after_fixtures:(out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py']:(out/(('resumed-'if a.resume_after_fixtures else'')+name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 for label,folder in [('baud','witnessed-baud-20261020'),('tables','witnessed-tables-20261020')]:
  if not a.resume_after_fixtures:command(label,[sys.executable,str(HERE.parent/folder/'run.py'),'--out',str(out/label),'--compiler',str(compiler),'--jobs',str(a.jobs),'--report-dir',str(ROOT/'.build/wk-whole-kernel/refresh-derived'/out.name/label)])
  elif not(out/label/'report.csv.gz').is_file():raise FileNotFoundError('fixture report missing: '+label)
  print(label+' complete',flush=True)
 command('application',[sys.executable,str(HERE.parent/'git-crc-latest-agent-20261020/run.py'),'--out',str(out/'application'),'--compiler',str(compiler),'--reference-run',str(ROOT/'results/wk-git-crc-latest-agent-20261020-01'),'--report-dir',str(ROOT/'.build/wk-whole-kernel/refresh-derived'/out.name/'application')])
 command('report',[sys.executable,str(HERE/'report.py'),str(out)])
 (out/(('resumed-'if a.resume_after_fixtures else'')+'clock.json.gz')).write_bytes(gzip.compress(json.dumps(dict(seconds=time.monotonic()-started)).encode()))
if __name__=='__main__':main()
