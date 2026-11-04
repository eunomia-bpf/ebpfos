#!/usr/bin/env python3
"""Retry the fixed witnessed fixture through standard compiled-unit leaf linking."""
import argparse,csv,gzip,json,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path);p.add_argument('--compose-ir',action='store_true');p.add_argument('--prior-run',type=Path,default=ROOT/'results/wk-witnessed-sparse-writes-20261021-02');p.add_argument('--baseline-priced-names',type=int);p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();prior=a.prior_run.resolve();plan=json.loads(gzip.decompress((prior/'plan.json.gz').read_bytes()));plan.pop('prior_run',None);plan.update(selected_before_run_ns=time.time_ns(),baseline_run=str(prior),compiled_unit_bodies=True,compose_ir=a.compose_ir,scope='same canonical bprm_stack_limits, complete408-byte typed stack, input recipe, written-byte hash and16384-call windows; existing compiled-unit leaf linking before caller binding; '+('compose prepared IR with global noinline calls'if a.compose_ir else'link separate ELF objects')+'; neither a compiler-only delta nor new source optimization')
 if a.baseline_priced_names is not None:plan['baseline_priced_names']=a.baseline_priced_names
 packed(out/'plan.json.gz',plan);state=dict(complete=False,phase='snapshot');commands=[];started=time.monotonic()
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic();r=subprocess.run([str(v)for v in argv],cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));commands.append(dict(stage=label,returncode=r.returncode,seconds=time.monotonic()-before,command=[str(v)for v in argv]));packed(out/'commands.json.gz',commands);print(label+' rc='+str(r.returncode),flush=True)
  if r.returncode:raise RuntimeError(label+' failed')
 try:
  compiler=a.compiler.resolve()if a.compiler else out/'compiler-snapshot'
  if not a.compiler:command('snapshot',[sys.executable,HERE.parent/'snapshot-compiler.py','--out',compiler,'--jobs','8'])
  identity=json.loads(gzip.decompress((compiler/'identity.json.gz').read_bytes()))
  if identity.get('source_key_after',identity['source_key'])!=identity['source_key']:raise RuntimeError('compiler changed during snapshot; no timing started')
  state['phase']='compile';packed(out/'state.json.gz',state);functions=out/'functions.txt';functions.write_text(plan['function']+'\n')
  command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',compiler,'--functions',functions,'--owned-sparse-writes','--compiled-unit-bodies',*(['--compose-ir']if a.compose_ir else[]),'--outer-clock','--compile-only','--scale-counts'])
  with gzip.open(out/'untimed/manifest.csv.gz','rt')as stream:manifest=list(csv.DictReader(stream))
  if len(manifest)!=1 or manifest[0]['status']!='ready':raise RuntimeError('compiler result: '+json.dumps(manifest))
  state['phase']='paired';packed(out/'state.json.gz',state)
  command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function',plan['function'],'--scale-counts','--outer-only','--report-dir',ROOT/'.build/wk-whole-kernel/linked-bodies-child'/out.name])
  state.update(complete=True,phase='complete')
 except Exception as error:state.update(error=str(error),failed_stage=state['phase'],phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  for work in out.rglob('work'):
   if(work.parent/'work.tar.gz').exists():continue
   with tarfile.open(work.parent/'work.tar.gz','w:gz')as stream:
    for file in work.iterdir():
     if not file.name.endswith('-guest'):stream.add(file,arcname='work/'+file.name)
  argv=[sys.executable,str(HERE/'report.py'),str(out)]
  if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
