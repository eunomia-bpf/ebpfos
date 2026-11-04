#!/usr/bin/env python3
"""Retry two recorded call-boundary failures through the frozen linked-body path."""
import argparse,concurrent.futures,csv,gzip,json,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
TARGETS=[('get_rr_interval_rt','--owned-map','wk-witnessed-map-late-binding-20261020-01','SC call bindings','incompatible compiled packet transport'),('tty_termios_encode_baud_rate','--owned-tables','wk-witnessed-baud-20261020-02/scale','V types','incompatible prototype or type version')]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-linked-bodies-20261021-01/compiler-snapshot');p.add_argument('--after-run',type=Path,help='wait for an existing timing run to stop before launching guests');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();state=dict(complete=False,phase='compile',KVM_boots=0);targets=[]
 identity=json.loads(gzip.decompress((a.compiler/'identity.json.gz').read_bytes()))
 for function,mode,source,owner,failure in TARGETS:
  source=ROOT/'results'/source;context=json.loads(gzip.decompress((source/'context.json.gz').read_bytes()));targets.append(dict(function=function,mode=mode,source=str(source),prior_compiler=context['compiler_identity']['source_key'],prior_owner=owner,prior_failure=failure))
 packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),compiler=str(a.compiler.resolve()),compiler_source_key=identity['source_key'],targets=targets,after_run=str(a.after_run.resolve())if a.after_run else None,historical_priced=19,denominator=279,scope='two previously recorded unpriced source bodies; same owned map/table recipes, canonical initializers and16384-call windows; current frozen compiler plus standard compiled-unit linking and prepared-IR composition; no source optimization, WK idiom fix or verifier change'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 packed(out/'state.json.gz',state)
 def command(folder,label,argv):
  began=time.monotonic();r=subprocess.run([str(v)for v in argv],cwd=ROOT,capture_output=True);(folder/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(folder/(label+'.json.gz'),dict(returncode=r.returncode,seconds=time.monotonic()-began,argv=[str(v)for v in argv]));return r.returncode
 def compile_one(target):
  function=target['function'];folder=out/function;folder.mkdir();functions=folder/'functions.txt';functions.write_text(function+'\n');status=dict(function=function,compiled=False,paired_complete=False,phase='compile')
  try:
   rc=command(folder,'compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',folder/'untimed','--compiler',a.compiler.resolve(),'--source-ir',Path(target['source'])/'source.bc.gz','--functions',functions,target['mode'],'--compiled-unit-bodies','--compose-ir','--outer-clock','--compile-only','--scale-counts'])
   path=folder/'untimed/manifest.csv.gz'
   if path.exists():
    with gzip.open(path,'rt')as stream:entries=list(csv.DictReader(stream))
    status.update(compiler_results=entries,compiled=rc==0 and len(entries)==1 and entries[0]['status']=='ready')
   status['returncode']=rc
  except Exception as error:status['error']=str(error);(folder/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
  packed(folder/'outcome.json.gz',status);print(function+' compiled='+str(status['compiled']),flush=True);return status
 try:
  with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:outcomes=list(pool.map(compile_one,targets))
  state['phase']='waiting for preceding timing';packed(out/'state.json.gz',state)
  if a.after_run:
   limit=time.monotonic()+21600
   while True:
    path=a.after_run/'state.json.gz';previous=json.loads(gzip.decompress(path.read_bytes()))if path.exists()else{}
    if previous.get('complete')or previous.get('phase','').startswith('stopped'):break
    if time.monotonic()>limit:raise RuntimeError('preceding timing run did not stop')
    time.sleep(5)
  state['phase']='paired';packed(out/'state.json.gz',state)
  for outcome in outcomes:
   folder=out/outcome['function']
   if outcome['compiled']:
    rc=command(folder,'paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',folder/'paired','--single-code',folder/'untimed','--function',outcome['function'],'--scale-counts','--outer-only','--report-dir',ROOT/'.build/wk-whole-kernel/linked-frontier-child'/out.name/outcome['function']]);path=folder/'paired/state.json.gz';actual=json.loads(gzip.decompress(path.read_bytes()))if path.exists()else{};state['KVM_boots']+=actual.get('KVM_boots',0);outcome.update(paired_complete=bool(actual.get('complete')),phase='complete'if actual.get('complete')else'paired refusal',paired_returncode=rc)
   else:outcome['phase']='compiler refusal'
   packed(folder/'outcome.json.gz',outcome);packed(out/'state.json.gz',state);print(outcome['function']+' paired_complete='+str(outcome['paired_complete']),flush=True)
  state.update(complete=True,phase='reported all outcomes')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  for work in out.rglob('work'):
   if(work.parent/'work.tar.gz').exists():continue
   with tarfile.open(work.parent/'work.tar.gz','w:gz')as archive:
    for member in work.iterdir():
     if not member.name.endswith('-guest'):archive.add(member,arcname='work/'+member.name)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run([str(v)for v in argv],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
