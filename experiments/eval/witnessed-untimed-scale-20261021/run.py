#!/usr/bin/env python3
"""Extend all remaining priced fixtures to fixed untimed16384-call windows."""
import argparse,csv,gzip,json,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-leaf-refresh-20261021-01/compiler');p.add_argument('--report-dir',type=Path);p.add_argument('--jobs',type=int,default=8);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);commands=[];state=dict(complete=False,phase='compiler');started=time.monotonic()
 if not(out/'plan.json.gz').exists():packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),targets=json.loads((HERE/'targets.json').read_text()),scope='same archived original IR and owned recipes; untimed16384-call windows; no fallback, idiom fix or verifier-budget change'))
 plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));packed(out/'state.json.gz',state)
 for name in ['run.py','report.py','targets.json']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic();result=subprocess.run([str(v)for v in argv],cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));commands.append(dict(stage=label,command=[str(v)for v in argv],returncode=result.returncode,seconds=time.monotonic()-before));packed(out/'commands.json.gz',commands);print(label+' rc='+str(result.returncode),flush=True);return result.returncode
 try:
  compiler=a.compiler.resolve()if a.compiler else out/'compiler'
  if not a.compiler and command('snapshot',[sys.executable,HERE.parent/'snapshot-compiler.py','--out',compiler,'--jobs',a.jobs]):raise RuntimeError('compiler snapshot failed')
  identity=json.loads(gzip.decompress((compiler/'identity.json.gz').read_bytes()));packed(out/'compiler-identity.json.gz',identity)
  if 'source_key_after'in identity and identity['source_key']!=identity['source_key_after']:raise RuntimeError('compiler sources changed during snapshot; no timing started')
  for i,target in enumerate(plan['targets']):
   label=target['label'];state['phase']=label;packed(out/'state.json.gz',state)
   command(label,[sys.executable,HERE.parent/'witnessed-paired-scale-20261020/run.py','--out',out/label,'--compiler',compiler,'--source-run',ROOT/target['source_run'],'--function',target['function'],'--fixture',target['fixture'],'--maximum-calls','16384','--report-dir',ROOT/'.build/wk-whole-kernel/untimed-scale-derived'/out.name/label])
  state.update(complete=True,phase='complete')
 except Exception as error:
  state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  for work in sorted(out.rglob('work')):
   if any(p.name=='work'for p in work.parents if p!=work):continue
   archive=work.parent/'work.tar.gz'
   if archive.exists():continue
   with tarfile.open(archive,'w:gz')as stream:
    for entry in work.iterdir():
     if not entry.name.endswith('-guest'):stream.add(entry,arcname='work/'+entry.name)
  argv=[sys.executable,str(HERE/'report.py'),str(out)]
  if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
