#!/usr/bin/env python3
"""Recompile the fixed SHA components, then run the balanced paired OpenSSL study."""
import argparse,gzip,json,shutil,subprocess,sys,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03');p.add_argument('--prior-run',type=Path,default=ROOT/'results/wk-openssl-paired-20261020-01');p.add_argument('--min-free-bytes',type=int,default=1_200_000_000);p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();state=dict(complete=False,phase='build',KVM_boots=0);started=time.monotonic();commands=[]
 packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),compiler=str(a.compiler.resolve()),source_run=str(a.source_run.resolve()),prior_run=str(a.prior_run.resolve()),scope='same original SHA bodies, component wrappers, fixed batching proposal and paired OpenSSL protocol at six sizes; current frozen compiler, no new search/retention decision or verifier change'));packed(out/'state.json.gz',state);(out/'prior-prices.csv.gz').write_bytes((a.prior_run/'report.csv.gz').read_bytes())
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic();r=subprocess.run([str(value)for value in argv],cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));commands.append(dict(stage=label,returncode=r.returncode,seconds=time.monotonic()-before,argv=[str(value)for value in argv]));packed(out/'commands.json.gz',commands);print(label+' rc='+str(r.returncode),flush=True)
  if r.returncode:raise RuntimeError(label+' failed')
 try:
  command('build',[sys.executable,HERE.parent/'openssl-batch-20261020/run.py','--out',out/'build','--compiler',a.compiler.resolve(),'--source-ir',a.source_run/'source.bc.gz','--build-only'])
  state['phase']='waiting for disk';packed(out/'state.json.gz',state);limit=time.monotonic()+21600
  # Past ENOSPC interrupted whole-image preparation. Two guest input trees
  # include the64MiB fixture; keep room for the concurrent verifier batches.
  while shutil.disk_usage(ROOT).free<a.min_free_bytes:
   if time.monotonic()>limit:raise RuntimeError('insufficient room for two OpenSSL guest input trees')
   state['free_bytes']=shutil.disk_usage(ROOT).free;packed(out/'state.json.gz',state);time.sleep(20)
  state['phase']='paired';packed(out/'state.json.gz',state)
  command('paired',[sys.executable,HERE.parent/'openssl-stream-20261020/run.py','--out',out/'paired','--source-run',out/'build','--protocol','paired','--report-dir',ROOT/'.build/wk-whole-kernel/openssl-refresh-child'/out.name])
  state.update(complete=True,phase='complete')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  state['KVM_boots']=len(list((out/'paired').glob('paired-[12]-command.json.gz')));packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started));argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run([str(value)for value in argv],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
