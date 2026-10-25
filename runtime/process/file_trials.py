"""Run per-object I/O-error trials against real BusyBox applications in KVM."""
import argparse,gzip,json,os,subprocess,sys
from pathlib import Path
from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions,compile_units,compile_callbacks


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole');p.add_argument('--repeats',type=int,default=2)
 p.add_argument('--backend',choices=['native','verified'],default='native')
 p.add_argument('--driver',type=Path,help='shared whole_kernel/batch_driver executable; required for verified callbacks')
 p.add_argument('--loop-fault',action='store_true')
 p.add_argument('--fault-stage',choices=['direct','binding','trials'],default='trials')
 p.add_argument('--scope-plugin',type=Path);p.add_argument('--loop-plugin',type=Path)
 p.add_argument('--direct-run',type=Path,help='retained direct stock rejection required before inserting checks')
 p.add_argument('--effects-reader',type=Path,help='retained U source-effects executable')
 p.add_argument('--file-revoke',action='store_true',help='revoke from the live file argument before the checked callback returns')
 p.add_argument('--source-retirement',action='store_true',help='prepare again after all old object code leases disappear')
 p.add_argument('--image-btf',type=Path,help='actual image ELF; needed for new compiler failure operations')
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 reader_args=['--effects-reader',str(a.effects_reader.resolve())] if a.effects_reader else []
 image_btf=a.image_btf.resolve() if a.image_btf else a.kernel_build.resolve()/'vmlinux'
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
  return q.stdout
 if not 1<=a.repeats<=8:p.error('one to eight repeats required')
 if a.loop_fault and a.backend!='verified':p.error('loop faults require stock verified callbacks')
 if a.file_revoke and (not a.loop_fault or a.fault_stage!='trials'):p.error('--file-revoke requires --loop-fault trials')
 if a.source_retirement and not a.file_revoke:p.error('--source-retirement requires --file-revoke')
 source=a.kernel_source.resolve()/'drivers/char/mem.c';original=source.read_text();recipe=a.kernel_build.resolve()/'drivers/char/.mem.o.cmd'
 before='static ssize_t write_null(struct file *file, const char __user *buf,\n\t\t\t  size_t count, loff_t *ppos)\n{\n\treturn count;\n}'
 if original.count(before)!=1:raise ValueError('Linux write_null source definition changed')
 units=[]
 definitions=([('original','return count;'),('loop','for (;;) {}'),('write','file->f_flags |= 1;\n\treturn -EIO;')]
     if a.loop_fault else [('original','return count;'),('eio','return -EIO;'),('enospc','return -ENOSPC;'),('write','file->f_flags |= 1;\n\treturn -EIO;')])
 for name,body in definitions:
  after=before.replace('static ssize_t','ssize_t').replace('return count;',body)
  units.append((name,original.replace(before,after)))
 if a.backend=='native':
  module_work,versions,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),recipe=recipe,root='write_null',module='rt_file_errors',units=units,work=w,out=out,run=run,pahole=a.pahole)
 else:
  if not a.driver:p.error('verified callbacks require --driver')
  _,effects=compile_units(build=a.kernel_build.resolve(),recipe=recipe,units=units,work=w,out=out,run=run)
  objects=compile_callbacks(effects=effects,root='write_null',driver=a.driver.resolve(),btf=a.kernel_build.resolve()/'vmlinux',work=w,out=out,run=run)
 if a.loop_fault and a.fault_stage!='direct':
  if not a.direct_run or not a.scope_plugin or not a.loop_plugin:p.error('checked faults require a direct rejection and both compiler plugins')
  boot=a.direct_run.resolve()/'run/object-link'
  replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  direct=next(row for row in replies if row.get('name')=='direct-loop')
  log=gzip.decompress((boot/('verifier-'+str(direct['step'])+'-0.log.gz')).read_bytes())
  if direct['errno']!=-22 or direct['kernel_publications']!=0 or b'infinite loop detected' not in log:raise ValueError('checks require a retained direct infinite-loop rejection')
  checked=w/'checked';checked.mkdir();scoped=checked/'scoped.bc';guarded=checked/'guarded.bc'
  environment=dict(os.environ,EBPFOS_TYPE_BTF=str(image_btf))
  pipeline='ebpfos-file-fault-scope<write_null>,verify' if a.file_revoke else 'ebpfos-callback-fault-scope<write_null>,verify'
  for label,plugin,pipeline,source,target in [('callback-fault-scope',a.scope_plugin,pipeline,w/'callback-1.optimized.bc',scoped),('callback-loop-check',a.loop_plugin,'ebpfos-checked-loop-backedges,verify',scoped,guarded)]:
   argv=['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes='+pipeline,str(source),'-o',str(target)]
   q=subprocess.run(argv,env=environment,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode()
  for path in [scoped,guarded]:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
  objects[1]=compile_callbacks(effects=[guarded],root='write_null',driver=a.driver.resolve(),btf=image_btf,work=checked,out=out/'checked-code',run=run,prefix_name='checked-loop',entry_section='iter/task_file' if a.file_revoke else 'raw_tp/rt_callback_load',native_file_input=a.file_revoke)[0]
  (out/'fault.json.gz').write_bytes(gzip.compress(json.dumps(dict(source='changed Linux write_null: for (;;) {}',direct_run=str(a.direct_run.resolve()),fault_stage=a.fault_stage,failure='live file revokes its view before ELOOP' if a.file_revoke else 'ELOOP return; supervisor revokes object view after application failure',source_effects='effect-free callback only',in_call_revoke=a.file_revoke)).encode()))
 if a.loop_fault and a.fault_stage in ['direct','binding']:
  member=dict(function='write_null',source_function='write_null',source=str(effects[1]),**objects[1])
  name='direct-loop' if a.fault_stage=='direct' else 'checked-loop'
  plan=w/'session.json';plan.write_text(json.dumps(dict(commands=[dict(op='baseline',function='write_null',source=str(effects[0])),dict(op='prepare',name=name,bindings=[member],expect_errno=-22 if a.fault_stage=='direct' else -91)])))
  run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode','verified-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--work',w/'link','--out',out/'run',*reader_args])
  return
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('application-runner',['clang-18','-static','-O2',*includes,'-I'+str(ROOT),ROOT/'tests/file-errors/workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'file-app'])
 for name in ['runtime/process/file_trials.py','runtime/link/source_module.py','runtime/link/include/object_selection.h','runtime/link/include/view_channel.h','tests/file-errors/workload.c']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 commands=[dict(op='baseline',function='write_null',source=str(effects[0]))]
 if a.backend=='native':commands.append(dict(op='exec',argv=['/bin/busybox','insmod','/rt_file_errors.ko']))
 commands.append(dict(op='exec',argv=['/bin/busybox','dd','if=/dev/zero','of=/input','bs=4096','count=8192']))
 if a.file_revoke:commands.append(dict(op='exec',argv=['/file-app','denied-load','/fault-object.o'],stdout='/output/denied.csv'))
 def prepare(name,index,**extra):
  member=dict(function='write_null',source_function='write_null',source=str(effects[index]))
  if a.backend=='native':member['replacement']=versions[index]['entries'][0]['target']
  else:member.update(objects[index])
  return dict(op='prepare',name=name,bindings=[member],**(dict(module='rt_file_errors') if a.backend=='native' else {}),**extra)
 commands.append(prepare('write',len(units)-1,expect_errno=-91))
 if a.backend=='verified':
  missing=prepare('missing-program',1,expect_errno=-2)
  missing['bindings'][0]['program']='missing_program'
  commands.append(missing)
 commands.append(dict(op='spawn',id='peer',argv=['/file-app','peer'],stdout='/output/peer.csv',ready=True))
 for app in ['dd','gzip']:
  commands.append(dict(op='exec',argv=['/file-app',app,'baseline_'+app,'0','0'],stdout='/output/baseline_'+app+'.csv'))
 for name,index,error in ([('loop',1,40)] if a.loop_fault else [('eio',1,5),('enospc',2,28)]):
  for app in ['dd','gzip']:
   for repeat in range(a.repeats):
    tag=name+'_'+app+'_'+str(repeat);commands.append(prepare(tag,index))
    if a.file_revoke:
     commands.append(dict(op='exec',view=tag,argv=['/file-app','handled',app,tag],stdout='/output/'+tag+'.csv',rollback_on_failure=True))
     commands.append(dict(op='exec',view=tag,argv=['/bin/busybox','false'],expect_errno=-130))
    else:
     commands.append(dict(op='exec',view=tag,argv=['/file-app',app,tag,str(error),'1'],stdout='/output/'+tag+'.csv',rollback_on_failure=True,expect_errno=-10))
     commands.append(dict(op='exec',argv=['/file-app',app,'recovered_'+tag,'0','2'],stdout='/output/recovered_'+tag+'.csv'))
    commands.append(dict(op='close_view',name=tag))
 if a.backend=='native':commands.append(dict(op='exec',argv=['/file-app','pinned'],stdout='/output/pinned.csv'))
 else:commands.append(dict(op='status',name=tag))
 commands += [dict(op='exec',argv=['/file-app','stop']),dict(op='join',id='peer')]
 if a.backend=='native':commands.append(dict(op='exec',argv=['/file-app','unload'],stdout='/output/unload.csv'))
 else:commands.append(dict(op='status',name=tag,release_wait_ms=5000))
 if a.source_retirement:
  commands += [prepare('after-drain',1),dict(op='close_view',name='after-drain'),dict(op='status',name='after-drain',release_wait_ms=5000)]
 plan=w/'session.json';plan.write_text(json.dumps(dict(commands=commands),indent=2)+'\n')
 files=['--file','rt_file_errors.ko='+str(module_work/'rt_file_errors.ko')] if a.backend=='native' else []
 if a.file_revoke:files+=['--file','fault-object.o='+objects[1]['object']]
 run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode',a.backend+'-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--work',w/'link','--out',out/'run','--file','file-app='+str(w/'file-app'),*files,*reader_args])


if __name__=='__main__':main()
