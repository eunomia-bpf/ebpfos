"""Check source effects before building or publishing a scheduler policy version."""
import argparse,gzip,json,subprocess
from pathlib import Path
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--kernel-source',type=Path);p.add_argument('--kernel-build',type=Path)
 p.add_argument('--source-ir',type=Path,help='retained full translation unit, optionally gzip compressed')
 p.add_argument('--function',action='append',help='export to read from retained source IR; repeat for a cohort')
 p.add_argument('--policy',choices=['yield','preempt-sync'],default='yield')
 p.add_argument('--before-reader',type=Path,help='optional frozen reader for an effects-only migration comparison')
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def run(label,args,cwd=None):
  args=list(map(str,args));q=subprocess.run(args,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
 inputs=[]
 if a.source_ir:
  if a.kernel_source or a.kernel_build:p.error('source-ir is separate from configured C intake')
  data=a.source_ir.read_bytes();data=gzip.decompress(data) if a.source_ir.suffix=='.gz' else data
  source=w/'source.bc';source.write_bytes(data);(out/'input.bc.gz').write_bytes(gzip.compress(data))
  for name in a.function or ['yield_task_fair']:inputs.append((name,name,source))
 else:
  if not a.kernel_source or not a.kernel_build:p.error('configured C intake needs kernel-source and kernel-build')
  if a.function:p.error('function selects retained source IR; configured C intake uses policy')
  source=a.kernel_source.resolve()/'kernel/sched/fair.c';text=source.read_text()
  if a.policy=='yield':
   root='yield_task_fair';prefix='static void yield_task_fair(';suffix='\nstatic bool yield_to_task_fair'
   start=text.index(prefix);end=text.index(suffix,start);original=text[start:end]
   guard='if (unlikely(rq->nr_running == 1))';assert original.count(guard)==1
   variants=[('original',original),('two',original.replace(guard,'if (unlikely(rq->nr_running <= 2))')),('write',original.replace('struct sched_entity *se = &curr->se;','struct sched_entity *se = &curr->se;\n\tcurr->flags |= PF_SUPERPRIV;'))]
   promote=lambda body:body.replace('static void yield_task_fair','void yield_task_fair')
  else:
   root='preempt_sync';prefix='static inline enum preempt_wakeup_action\npreempt_sync(';suffix='\nstatic void wakeup_preempt_fair'
   start=text.index(prefix);end=text.index(suffix,start);original=text[start:end]
   before='return PREEMPT_WAKEUP_RESCHED;';assert original.count(before)==1
   variants=[('original',original),('policy',original.replace(before,'return PREEMPT_WAKEUP_PICK;')),('write',original.replace('u64 threshold, delta;','u64 threshold, delta;\n\trq->nr_running = 0;'))]
   promote=lambda body:body.replace('static inline enum preempt_wakeup_action','enum preempt_wakeup_action')
  units=[]
  for name,body in variants:
   assert name=='original' or body!=original
   units.append((name,text[:start]+promote(body)+text[end:]))
  _,effects=compile_units(build=a.kernel_build.resolve(),recipe=a.kernel_build.resolve()/'kernel/sched/.fair.o.cmd',units=units,work=w,out=out,run=run)
  for (name,_),bc in zip(units,effects):inputs.append((name,root,bc))
 for name,function,bc in inputs:
  for phase,reader in ([('before',a.before_reader)] if a.before_reader else [])+[('after',a.reader)]:
   target=w/(name+'.'+phase+'.json')
   run(name+'-'+phase,[reader.resolve(),'--input',bc,'--function',function,'--shared-state','--linux-primitives','--output',target])
   (out/(target.name+'.gz')).write_bytes(gzip.compress(target.read_bytes()))
 for name in ['runtime/process/scheduler_effects.py','runtime/link/source_module.py']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 print(json.dumps(dict(source=str(source),functions=[item[1] for item in inputs],variants=len(inputs),execution=False)))


if __name__=='__main__':main()
