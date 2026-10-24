"""Source-check a real global file update beside an independent object version."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
from runtime.pipeline import ROOT
from runtime.source_module import build_versions,compile_units


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','effects-reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole');p.add_argument('--resume',action='store_true');a=p.parse_args()
 w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=a.resume);out.mkdir(parents=True,exist_ok=a.resume)
 for name in ['runtime/global_file_check.py','tests/file-errors/global_workload.c','runtime/include/view_channel.h']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
 original=(a.kernel_source/'drivers/char/mem.c').read_text();recipe=a.kernel_build.resolve()/'drivers/char/.mem.o.cmd'
 seek='static loff_t null_lseek(struct file *file, loff_t offset, int orig)\n{\n\treturn file->f_pos = 0;\n}'
 write='static ssize_t write_null(struct file *file, const char __user *buf,\n\t\t\t  size_t count, loff_t *ppos)\n{\n\treturn count;\n}'
 if original.count(seek)!=1 or original.count(write)!=1:raise ValueError('Linux file operation definition changed')
 base=original.replace(seek,seek.replace('static loff_t','loff_t')).replace(write,write.replace('static ssize_t','ssize_t'))
 changed_seek=base.replace('return file->f_pos = 0;','file->f_pos = 0;\n\treturn 7;',1)
 changed_write=base.replace(write.replace('static ssize_t','ssize_t'),write.replace('static ssize_t','ssize_t').replace('return count;','return -EIO;'))
 bad=base.replace(write.replace('static ssize_t','ssize_t'),write.replace('static ssize_t','ssize_t').replace('return count;','file->f_flags |= 1;\n\treturn -EIO;'))
 _,baseline=compile_units(build=a.kernel_build.resolve(),recipe=recipe,units=[('baseline',base),('bad',bad)],work=w,out=out,run=run)
 versions={}
 for label,module,root,text in [('private','rt_file_private','null_lseek',changed_seek),('global','rt_file_global','write_null',changed_write)]:
  directory=w/label;directory.mkdir(exist_ok=a.resume);destination=out/label;destination.mkdir(exist_ok=a.resume)
  def scoped_run(name,argv,cwd=None):return run(label+'-'+name,argv,cwd)
  built,entries,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),recipe=recipe,root=root,module=module,units=[(label,text)],work=directory,out=destination,run=scoped_run,pahole=a.pahole)
  versions[label]=dict(module=module,path=built/(module+'.ko'),function=root,replacement=entries[0]['entries'][0]['target'],source_function=root,source=str(effects[0]))
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('workload',['clang-18','-static','-O2',*includes,'-I'+str(ROOT),ROOT/'tests/file-errors/global_workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'file-global'])
 def binding(label):return {k:v for k,v in versions[label].items() if k not in ['module','path']}
 commands=[dict(op='baseline',function=name,source=str(baseline[0])) for name in ['null_lseek','write_null']]
 for label in ['private','global']:commands.append(dict(op='exec',argv=['/bin/busybox','insmod','/'+versions[label]['module']+'.ko']))
 commands += [dict(op='prepare',name='private-seek',module=versions['private']['module'],bindings=[binding('private')]),dict(op='spawn',id='held',view='private-seek',argv=['/file-global','hold'],stdout='/output/held.csv',ready=True),dict(op='close_view',name='private-seek')]
 commands.append(dict(op='prepare_global',name='bad-write',module=versions['global']['module'],bindings=[dict(binding('global'),source=str(baseline[1]))],expect_errno=-91))
 def phase(name,error):return dict(op='exec',argv=['/file-global','phase',name,str(error)],stdout='/output/global-'+name+'.csv')
 commands += [phase('before',0),dict(op='prepare_global',name='global-write',module=versions['global']['module'],bindings=[binding('global')]),phase('prepared',0),dict(op='switch_global',**{'from':0,'to':1}),phase('linked',5),dict(op='switch_global',**{'from':1,'to':0}),phase('restored',0),dict(op='close_global'),dict(op='exec',argv=['/file-global','unload',versions['global']['module']],stdout='/output/global-unload.csv'),phase('unloaded',0),dict(op='status',name='private-seek'),dict(op='exec',argv=['/file-global','stop']),dict(op='join',id='held'),dict(op='exec',argv=['/file-global','unload',versions['private']['module']],stdout='/output/private-unload.csv'),dict(op='status',name='private-seek',release_wait_ms=5000)]
 plan=w/'session.json';plan.write_text(json.dumps(dict(commands=commands),indent=2))
 guest_work=w/'link';attempt=0
 while guest_work.exists():attempt+=1;guest_work=w/('link-'+str(attempt))
 files=['--file','file-global='+str(w/'file-global')]
 for row in versions.values():files+=['--file',row['module']+'.ko='+str(row['path'])]
 run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode','native-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--effects-reader',a.effects_reader.resolve(),'--work',guest_work,'--out',out/'run',*files])


if __name__=='__main__':main()
