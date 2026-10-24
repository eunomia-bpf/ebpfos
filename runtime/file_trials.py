"""Run per-object I/O-error trials against real BusyBox applications in KVM."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
from runtime.pipeline import ROOT
from runtime.source_module import build_versions


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole');p.add_argument('--repeats',type=int,default=2)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
  return q.stdout
 if not 1<=a.repeats<=8:p.error('one to eight repeats required')
 source=a.kernel_source.resolve()/'drivers/char/mem.c';original=source.read_text();recipe=a.kernel_build.resolve()/'drivers/char/.mem.o.cmd'
 before='static ssize_t write_null(struct file *file, const char __user *buf,\n\t\t\t  size_t count, loff_t *ppos)\n{\n\treturn count;\n}'
 if original.count(before)!=1:raise ValueError('Linux write_null source definition changed')
 units=[]
 for name,body in [('original','return count;'),('eio','return -EIO;'),('enospc','return -ENOSPC;'),('write','file->f_flags |= 1;\n\treturn -EIO;')]:
  after=before.replace('static ssize_t','ssize_t').replace('return count;',body)
  units.append((name,original.replace(before,after)))
 module_work,versions,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),recipe=recipe,root='write_null',module='rt_file_errors',units=units,work=w,out=out,run=run,pahole=a.pahole)
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('application-runner',['clang-18','-static','-O2',*includes,'-I'+str(ROOT),ROOT/'tests/file-errors/workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'file-app'])
 for name in ['runtime/file_trials.py','runtime/source_module.py','runtime/include/object_selection.h','runtime/include/view_channel.h','tests/file-errors/workload.c']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 commands=[dict(op='baseline',function='write_null',source=str(effects[0])),dict(op='exec',argv=['/bin/busybox','insmod','/rt_file_errors.ko']),dict(op='exec',argv=['/bin/busybox','dd','if=/dev/zero','of=/input','bs=4096','count=8192'])]
 def prepare(name,index,**extra):return dict(op='prepare',name=name,module='rt_file_errors',bindings=[dict(function='write_null',source_function='write_null',replacement=versions[index]['entries'][0]['target'],source=str(effects[index]))],**extra)
 commands.append(prepare('write',3,expect_errno=-91))
 commands.append(dict(op='spawn',id='peer',argv=['/file-app','peer'],stdout='/output/peer.csv',ready=True))
 for app in ['dd','gzip']:
  commands.append(dict(op='exec',argv=['/file-app',app,'baseline_'+app,'0','0'],stdout='/output/baseline_'+app+'.csv'))
 for name,index,error in [('eio',1,5),('enospc',2,28)]:
  for app in ['dd','gzip']:
   for repeat in range(a.repeats):
    tag=name+'_'+app+'_'+str(repeat);commands.append(prepare(tag,index))
    commands.append(dict(op='exec',view=tag,argv=['/file-app',app,tag,str(error),'1'],stdout='/output/'+tag+'.csv',rollback_on_failure=True,expect_errno=-10))
    commands.append(dict(op='exec',argv=['/file-app',app,'recovered_'+tag,'0','2'],stdout='/output/recovered_'+tag+'.csv'))
    commands.append(dict(op='close_view',name=tag))
 commands += [dict(op='exec',argv=['/file-app','pinned'],stdout='/output/pinned.csv'),dict(op='exec',argv=['/file-app','stop']),dict(op='join',id='peer'),dict(op='exec',argv=['/file-app','unload'],stdout='/output/unload.csv')]
 plan=w/'session.json';plan.write_text(json.dumps(dict(commands=commands),indent=2)+'\n')
 run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode','native-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--work',w/'link','--out',out/'run','--file','file-app='+str(w/'file-app'),'--file','rt_file_errors.ko='+str(module_work/'rt_file_errors.ko')])


if __name__=='__main__':main()
