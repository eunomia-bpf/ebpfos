#!/usr/bin/env python3
"""Price the admitted table-reader fixture at scale with interleaved native controls."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-eval-compiler-20261020-03');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-compiler-refresh-20261020-01/tables/scale');p.add_argument('--function',default='build_open_flags');p.add_argument('--fixture',choices=['tables','memory','writes','sparse','signal','tnum'],default='tables');p.add_argument('--maximum-calls',choices=[1024,16384],type=int,default=16384);p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();commands=[]
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(dict(compiler=str(a.compiler.resolve()),source_run=str(a.source_run.resolve()),function=a.function,fixture=a.fixture,maximum_calls=a.maximum_calls,counts=[0,1024,4096,16384]if a.maximum_calls==16384 else[0,64,256,1024],replays=16 if a.maximum_calls==16384 else 256,scope=f'same owned-{a.fixture} input/output recipe; original source; untimed caller; interleaved native and three identical separately loaded compiled copies; no new witnessed name')).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic();log=out/(label+'.log')
  with log.open('wb')as stream:r=subprocess.run(argv,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
  log.with_suffix('.log.gz').write_bytes(gzip.compress(log.read_bytes()));log.unlink();commands.append(dict(stage=label,command=argv,returncode=r.returncode,seconds=time.monotonic()-before));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));print(label+' rc='+str(r.returncode),flush=True);return r.returncode
 functions=out/'functions.txt';functions.write_text(a.function+'\n')
 rc=command('compile',[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/'untimed'),'--compiler',str(a.compiler.resolve()),'--source-ir',str(a.source_run.resolve()/'source.bc.gz'),'--functions',str(functions),('--signal-inputs'if a.fixture=='signal'else'--tnum-inputs'if a.fixture=='tnum'else'--owned-'+a.fixture),'--outer-clock','--compile-only',*(['--scale-counts']if a.maximum_calls==16384 else[])])
 if not rc:rc=command('paired',[sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/run.py'),'--out',str(out/'paired'),'--single-code',str(out/'untimed'),'--function',a.function,'--scale-counts'if a.maximum_calls==16384 else'--medium-counts','--outer-only','--report-dir',str(ROOT/'.build/wk-whole-kernel/paired-scale-derived'/out.name)])
 (out/'clock.json.gz').write_bytes(gzip.compress(json.dumps(dict(seconds=time.monotonic()-started,returncode=rc)).encode()))
 argv=[sys.executable,str(HERE/'report.py'),str(out)]
 if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
 subprocess.run(argv,cwd=ROOT,check=True)
if __name__=='__main__':main()
