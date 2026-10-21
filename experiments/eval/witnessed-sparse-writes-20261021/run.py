#!/usr/bin/env python3
"""Price newly admitted bprm_stack_limits using its complete owned input object."""
import argparse,csv,gzip,json,shutil,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-leaf-refresh-20261021-01/compiler');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-20261020T225407Z');p.add_argument('--prior-run',type=Path,help='retained lowered-unit diagnostic, excluded from native pricing');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();state=dict(complete=False,phase='preparation');commands=[];name='bprm_stack_limits';source=a.source_run.resolve();w=out/'work';w.mkdir()
 with gzip.open(source/'per-function.jsonl.gz','rt')as stream:entry=next(row for row in map(json.loads,stream)if row['function']==name)
 packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),function=name,source_run=str(source),source_ir='/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc',prior_run=str(a.prior_run.resolve())if a.prior_run else None,source_id=entry['id'],source_own_admitted=entry['own_body_admitted'],source_closure_complete=entry['closure_complete'],source_instructions=entry['instructions'],maximum_calls=16384,scope='complete owned linux_binprm object; bounded argc/envc and stack/resource-limit values; zero initial state; hash written bytes and return; original body and existing compiler passes; no idiom or verifier fix'))
 for file in ['run.py','report.py']:(out/(file+'.gz')).write_bytes(gzip.compress((HERE/file).read_bytes()))
 def command(label,argv):
  before=time.monotonic();r=subprocess.run([str(v)for v in argv],cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));commands.append(dict(stage=label,returncode=r.returncode,seconds=time.monotonic()-before,command=[str(v)for v in argv]));packed(out/'commands.json.gz',commands);print(label+' rc='+str(r.returncode),flush=True)
  if r.returncode:raise RuntimeError(label+' failed')
 try:
  functions=out/'functions.txt';functions.write_text(name+'\n')
  while shutil.disk_usage(ROOT).free<512_000_000:
   state.update(phase='waiting-for-disk',free_bytes=shutil.disk_usage(ROOT).free);packed(out/'state.json.gz',state);time.sleep(30)
  state['phase']='compile';packed(out/'state.json.gz',state)
  command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',a.compiler.resolve(),'--functions',functions,'--owned-sparse-writes','--outer-clock','--compile-only','--scale-counts'])
  with gzip.open(out/'untimed/manifest.csv.gz','rt')as stream:manifest=list(csv.DictReader(stream))
  if len(manifest)!=1 or manifest[0]['status']!='ready':raise RuntimeError('compiler result: '+json.dumps(manifest))
  state['phase']='paired';packed(out/'state.json.gz',state)
  command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function',name,'--scale-counts','--outer-only','--report-dir',ROOT/'.build/wk-whole-kernel/sparse-writes-child'/out.name])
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
