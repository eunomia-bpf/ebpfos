#!/usr/bin/env python3
"""Price the eleven remaining scalar/void fixtures with interleaved controls."""
import argparse,gzip,json,shutil,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-leaf-refresh-20261021-01/compiler');p.add_argument('--report-dir',type=Path);p.add_argument('--leaf-run',type=Path,default=ROOT/'results/wk-witnessed-leaf-refresh-20261021-01');p.add_argument('--scale-run',type=Path,default=ROOT/'results/wk-witnessed-untimed-scale-20261021-01');a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();commands=[];state=dict(complete=False,phase='compiler')
 compiler=a.compiler.resolve();identity=json.loads(gzip.decompress((compiler/'identity.json.gz').read_bytes()));packed(out/'compiler-identity.json.gz',identity)
 if identity.get('source_key_after',identity['source_key'])!=identity['source_key']:raise RuntimeError('unstable compiler snapshot')
 packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),targets=json.loads((HERE/'targets.json').read_text()),prior_price_runs=[str(a.leaf_run.resolve()),str(a.scale_run.resolve())],scope='unchanged archived Linux IR and recipes; untimed16384-call windows; frozen compiler; no fallback or verifier-budget change'))
 plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()))
 for name in ['run.py','report.py','targets.json']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(folder,label,argv,history):
  before=time.monotonic();result=subprocess.run([str(v)for v in argv],cwd=ROOT,capture_output=True);(folder/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));history.append(dict(stage=label,command=[str(v)for v in argv],returncode=result.returncode,seconds=time.monotonic()-before));packed(folder/'commands.json.gz',history);print(folder.name+' '+label+' rc='+str(result.returncode),flush=True);return result.returncode
 try:
  for target in plan['targets']:
   while shutil.disk_usage(ROOT).free<1_200_000_000:
    state.update(phase='waiting-for-disk',next_function=target['function']);packed(out/'state.json.gz',state);time.sleep(30)
   state.update(phase=target['label']);packed(out/'state.json.gz',state);child=out/target['label'];child.mkdir();history=[];before=time.monotonic()
   packed(child/'plan.json.gz',dict(compiler=str(compiler),source_run=str(ROOT/target['source_run']),function=target['function'],fixture=target['fixture'],maximum_calls=16384,counts=[0,1024,4096,16384],replays=16,scope='unchanged scalar/void recipe; untimed caller; interleaved native and three identical separately loaded compiled copies'))
   functions=child/'functions.txt';functions.write_text(target['function']+'\n')
   rc=command(child,'compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',child/'untimed','--compiler',compiler,'--source-ir',ROOT/target['source_run']/'source.bc.gz','--functions',functions,*(['--pure-void']if target['fixture']=='void'else[]),'--outer-clock','--compile-only','--scale-counts'],history)
   if not rc:rc=command(child,'paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',child/'paired','--single-code',child/'untimed','--function',target['function'],'--scale-counts','--outer-only','--report-dir',ROOT/'.build/wk-whole-kernel/pure-paired-derived'/out.name/target['label']],history)
   packed(child/'clock.json.gz',dict(seconds=time.monotonic()-before,returncode=rc))
   # Keep the shared fixture reader unchanged while preceding publications replay it.
   command(out,target['label'],[sys.executable,HERE.parent/'witnessed-paired-scale-20261020/report.py',child,'--report-dir',ROOT/'.build/wk-whole-kernel/pure-scale-derived'/out.name/target['label']],commands)
   for work in child.rglob('work'):
    with tarfile.open(work.parent/'work.tar.gz','w:gz')as stream:
     for entry in work.iterdir():
      if not entry.name.endswith('-guest'):stream.add(entry,arcname='work/'+entry.name)
  state.update(complete=True,phase='complete')
 except Exception as error:
  state.update(phase='stopped',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  argv=[sys.executable,str(HERE/'report.py'),str(out)]
  if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
