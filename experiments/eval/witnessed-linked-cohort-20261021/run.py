#!/usr/bin/env python3
"""Recheck nineteen fixed recipes through compiled-unit linking and prepared-IR composition."""
import argparse,concurrent.futures,csv,gzip,io,json,os,subprocess,sys,tarfile,threading,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
MODES={'pure':[],'pure-void':['--pure-void'],'owned-readonly':['--owned-memory'],'signal-classification':['--signal-inputs'],'tnum-step':['--tnum-inputs'],'owned-sparse-readonly':['--owned-sparse'],'owned-writes':['--owned-writes'],'owned-writes-constant-tables':['--owned-tables']}
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-linked-bodies-20261021-01/compiler-snapshot');p.add_argument('--jobs',type=int,default=4);p.add_argument('--report-dir',type=Path)
 p.add_argument('--baseline-run',type=Path,help='reuse a completed linked cohort source/recipe list and its actual comparison prices');p.add_argument('--frontier-run',type=Path,help='add previously priced functions from a completed linked frontier')
 for label,folder in [('pure','witnessed-untimed-pure'),('scale','witnessed-untimed-scale'),('leaf','witnessed-leaf-refresh')]:p.add_argument('--'+label+'-run',type=Path,default=ROOT/'results'/('wk-'+folder+'-20261021-01'))
 a=p.parse_args();out=a.out.resolve();
 if out.exists()and any(out.glob('*/untimed')):raise RuntimeError('preserve existing compilation/timing outcomes')
 out.mkdir(exist_ok=True);targets=[];old=[];state=dict(complete=False,phase='compile',KVM_boots=0);started=time.monotonic()
 for label in ([]if a.baseline_run else ['pure','scale','leaf']):
  source=getattr(a,label+'_run').resolve()
  with gzip.open(source/'report.csv.gz','rt')as stream:old.extend(r for r in csv.DictReader(stream)if r['kind']=='call_price')
  for pair in source.glob('*/paired'):
   plan=json.loads(gzip.decompress((pair/'plan.json.gz').read_bytes()));unit=pair.parent/'untimed';context=json.loads(gzip.decompress((unit/'context.json.gz').read_bytes()));targets.append(dict(function=plan['function'],fixture=context['fixture'],mode=MODES[context['fixture']],source=str(unit),prior_compiler=context['compiler_identity']['source_key']))
 if a.baseline_run:
  source=a.baseline_run.resolve();baseline=json.loads(gzip.decompress((source/'plan.json.gz').read_bytes()))
  with gzip.open(source/'report.csv.gz','rt')as stream:old.extend(r for r in csv.DictReader(stream)if r['kind']=='call_price')
  for target in baseline['targets']:targets.append(dict(target,prior_compiler=baseline['compiler_source_key'],prior_pair=str(source/target['function']/'paired')))
 if a.frontier_run:
  source=a.frontier_run.resolve();frontier=json.loads(gzip.decompress((source/'plan.json.gz').read_bytes()))
  with gzip.open(source/'report.csv.gz','rt')as stream:old.extend(r for r in csv.DictReader(stream)if r['kind']=='call_price')
  for target in frontier['targets']:
   outcome=json.loads(gzip.decompress((source/target['function']/'outcome.json.gz').read_bytes()))
   if outcome['paired_complete']:
    mode=[target['mode']];fixture=next(name for name,flags in MODES.items()if flags==mode);targets.append(dict(function=target['function'],fixture=fixture,mode=mode,source=target['source'],prior_compiler=frontier['compiler_source_key'],prior_pair=str(source/target['function']/'paired')))
 if not targets or len({r['function']for r in targets})!=len(targets)or(not a.baseline_run and len(targets)!=19):raise RuntimeError('expected a distinct, complete baseline recipe list')
 identity=json.loads(gzip.decompress((a.compiler/'identity.json.gz').read_bytes()));plan=dict(selected_before_run_ns=time.time_ns(),compiler=str(a.compiler.resolve()),compiler_source_key=identity['source_key'],targets=targets,scope=f'fixed{len(targets)} source IRs,input recipes and16384-call windows; current frozen compiler plus standard compiled-unit body linking and prepared-IR composition; no source optimization or verifier change; not a compiler-only timing delta; compile independently in parallel then time one fixture at a time; actual failures remain outcomes')
 if a.baseline_run:plan.update(baseline_run=str(a.baseline_run.resolve()),frontier_run=str(a.frontier_run.resolve())if a.frontier_run else None,packaging_unchanged=True,historically_priced=len(targets))
 packed(out/'plan.json.gz',plan)
 if identity.get('source_key_after',identity['source_key'])!=identity['source_key']:raise RuntimeError('source changed during compiler snapshot')
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 stream=io.StringIO(newline='');fields=list(dict.fromkeys(k for row in old for k in row));writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(old);(out/'prior-prices.csv.gz').write_bytes(gzip.compress(stream.getvalue().encode()));packed(out/'state.json.gz',state)
 def command(parent,label,argv):
  began=time.monotonic();r=subprocess.run([str(v)for v in argv],cwd=ROOT,capture_output=True);(parent/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(parent/(label+'.json.gz'),dict(returncode=r.returncode,seconds=time.monotonic()-began,command=[str(v)for v in argv]));return r.returncode
 shared={};share_lock=threading.Lock()
 def share_compiler(folder):
  # A worker has exited before its immutable tool inputs are shared. This
  # bounds tool duplication by active workers rather than total functions.
  with share_lock:
   for tool in(folder/'untimed/work/compiler').glob('*'):
    if not tool.is_file():continue
    if tool.name not in shared:shared[tool.name]=tool;continue
    original=shared[tool.name]
    if tool.read_bytes()==original.read_bytes():temporary=tool.with_name(tool.name+'.shared');os.link(original,temporary);os.replace(temporary,tool)
 def compile_one(target):
  name=target['function'];folder=out/name;folder.mkdir();functions=folder/'functions.txt';functions.write_text(name+'\n');status=dict(function=name,fixture=target['fixture'],compiled=False,admitted=False,phase='compile')
  try:
   rc=command(folder,'compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',folder/'untimed','--compiler',a.compiler.resolve(),'--source-ir',Path(target['source'])/'source.bc.gz','--functions',functions,*target['mode'],'--compiled-unit-bodies','--compose-ir','--outer-clock','--compile-only','--scale-counts']);manifest=folder/'untimed/manifest.csv.gz'
   if manifest.exists():
    with gzip.open(manifest,'rt')as stream:entries=list(csv.DictReader(stream))
    status['compiler_results']=entries;status['compiled']=len(entries)==1 and entries[0]['status']=='ready'and rc==0
   status['returncode']=rc
  except Exception as error:status['error']=str(error);(folder/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
  share_compiler(folder);packed(folder/'outcome.json.gz',status);print(name+' compiled='+str(status['compiled']),flush=True);return status
 try:
  with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs)as pool:outcomes=list(pool.map(compile_one,targets))
  packed(out/'compile-outcomes.json.gz',outcomes);state['phase']='paired';packed(out/'state.json.gz',state)
  for status in outcomes:
   folder=out/status['function']
   if status['compiled']:
    rc=command(folder,'paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',folder/'paired','--single-code',folder/'untimed','--function',status['function'],'--scale-counts','--outer-only','--report-dir',ROOT/'.build/wk-whole-kernel/linked-cohort-child'/out.name/status['function']]);p=folder/'paired/state.json.gz';actual=json.loads(gzip.decompress(p.read_bytes()))if p.exists()else{};state['KVM_boots']+=actual.get('KVM_boots',0);status.update(admitted=bool(actual.get('complete')),phase='complete'if actual.get('complete')else'verifier or paired failure',paired_returncode=rc)
   else:status['phase']='compiler failure'
   packed(folder/'outcome.json.gz',status);packed(out/'state.json.gz',state);print(status['function']+' admitted='+str(status['admitted']),flush=True)
  state.update(complete=True,phase='reported all outcomes')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  for work in out.rglob('work'):
   if(work.parent/'work.tar.gz').exists():continue
   with tarfile.open(work.parent/'work.tar.gz','w:gz')as archive:
    for member in work.iterdir():
     if not member.name.endswith('-guest'):archive.add(member,arcname='work/'+member.name)
  argv=[sys.executable,str(HERE/'report.py'),str(out)]
  if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
