"""Check source effects before building or publishing a scheduler policy version."""
import argparse,gzip,json,subprocess
from pathlib import Path
from runtime.pipeline import ROOT
from runtime.source_module import compile_units


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['kernel-source','kernel-build','reader','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--before-reader',type=Path,help='optional frozen reader for an effects-only migration comparison')
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def run(label,args,cwd=None):
  args=list(map(str,args));q=subprocess.run(args,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
 source=a.kernel_source.resolve()/'kernel/sched/fair.c';text=source.read_text()
 start=text.index('static void yield_task_fair(');end=text.index('\nstatic bool yield_to_task_fair',start);original=text[start:end]
 guard='if (unlikely(rq->nr_running == 1))';assert original.count(guard)==1
 units=[]
 for name,body in [('original',original),('two',original.replace(guard,'if (unlikely(rq->nr_running <= 2))')),('write',original.replace('struct sched_entity *se = &curr->se;','struct sched_entity *se = &curr->se;\n\tcurr->flags |= PF_SUPERPRIV;'))]:
  assert name=='original' or body!=original
  units.append((name,text[:start]+body.replace('static void yield_task_fair','void yield_task_fair')+text[end:]))
 _,effects=compile_units(build=a.kernel_build.resolve(),recipe=a.kernel_build.resolve()/'kernel/sched/.fair.o.cmd',units=units,work=w,out=out,run=run)
 for (name,_),bc in zip(units,effects):
  for phase,reader in ([('before',a.before_reader)] if a.before_reader else [])+[('after',a.reader)]:
   target=w/(name+'.'+phase+'.json')
   run(name+'-'+phase,[reader.resolve(),'--input',bc,'--function','yield_task_fair','--shared-state','--linux-primitives','--output',target])
   (out/(target.name+'.gz')).write_bytes(gzip.compress(target.read_bytes()))
 for name in ['runtime/scheduler_effects.py','runtime/source_module.py']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 print(json.dumps(dict(source=str(source),function='yield_task_fair',variants=len(units),execution=False)))


if __name__=='__main__':main()
