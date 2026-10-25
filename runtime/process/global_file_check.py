"""Source-check a real global file update beside an independent object version."""
import argparse,gzip,json,os,subprocess,sys
from pathlib import Path
from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions,compile_units,compile_callbacks


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','effects-reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole');p.add_argument('--resume',action='store_true')
 p.add_argument('--verified-file-versions',type=Path,help='fault and peer write_null members: source IR, object, program and compiled function; checked at load')
 p.add_argument('--private-backend',choices=['native','verified'],default='native')
 p.add_argument('--driver',type=Path);p.add_argument('--image-btf',type=Path)
 p.add_argument('--protected-check',action='store_true',help='also check native global refusal in a separate protected-mode boot')
 a=p.parse_args();mixed=bool(a.verified_file_versions)
 verified_private=a.private_backend=='verified'
 if verified_private and (mixed or not a.driver or not a.image_btf):p.error('verified private seek requires driver/image-btf and cannot combine with verified-file-versions')
 w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=a.resume);out.mkdir(parents=True,exist_ok=a.resume)
 (w/'tmp').mkdir(exist_ok=True);os.environ['TMPDIR']=str(w/'tmp');os.environ['EBPFOS_EFFECTS_CACHE']=str(w/'effects-cache')
 for name in ['runtime/process/global_file_check.py','tests/file-errors/global_workload.c','runtime/link/include/view_channel.h']:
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
 if mixed:bad=base.replace('return file->f_pos = 0;','file->f_flags |= 1;\n\treturn file->f_pos = 0;',1)
 _,baseline=compile_units(build=a.kernel_build.resolve(),recipe=recipe,units=[('baseline',base),('bad',bad)],work=w,out=out,run=run)
 versions={}
 native_versions=[('global','rt_file_global','null_lseek',changed_seek)] if mixed else [('private','rt_file_private','null_lseek',changed_seek),('global','rt_file_global','write_null',changed_write)]
 if verified_private:native_versions=[row for row in native_versions if row[0]!='private']
 for label,module,root,text in native_versions:
  directory=w/label;directory.mkdir(exist_ok=a.resume);destination=out/label;destination.mkdir(exist_ok=a.resume)
  def scoped_run(name,argv,cwd=None):return run(label+'-'+name,argv,cwd)
  built,entries,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),recipe=recipe,root=root,module=module,units=[(label,text)],work=directory,out=destination,run=scoped_run,pahole=a.pahole)
  versions[label]=dict(module=module,path=built/(module+'.ko'),function=root,replacement=entries[0]['entries'][0]['target'],source_function=root,source=str(effects[0]))
 if verified_private:
  _,effects=compile_units(build=a.kernel_build.resolve(),recipe=recipe,units=[('private',changed_seek)],work=w,out=out,run=run)
  private=compile_callbacks(effects=effects,root='null_lseek',driver=a.driver.resolve(),btf=a.image_btf.resolve(),work=w,out=out,run=run,entry_section='iter/task_file',native_file_input=True,native_entry_contracts=True)[0]
  private.update(function='null_lseek',source_function='null_lseek',source=str(effects[0]),component_fields=True)
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('workload',['clang-18','-static','-O2',*includes,'-I'+str(ROOT),ROOT/'tests/file-errors/global_workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'file-global'])
 def binding(label):return {k:v for k,v in versions[label].items() if k not in ['module','path']}
 commands=[dict(op='baseline',function=name,source=str(baseline[0])) for name in ['null_lseek','write_null']]
 for row in versions.values():commands.append(dict(op='exec',argv=['/bin/busybox','insmod','/'+row['module']+'.ko']))
 if mixed:
  offers=json.loads(a.verified_file_versions.read_text());(out/'verified-file-versions.json.gz').write_bytes(gzip.compress(a.verified_file_versions.read_bytes()))
  for name in ['fault','peer']:
   member=dict(offers[name]);assert member['function']=='write_null'
   for field in ['source','object']:
    path=(a.verified_file_versions.resolve().parent/member[field]).resolve();member[field]=str(path)
    (out/('verified-'+name+'-'+field+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
   commands += [dict(op='prepare',name=name,bindings=[member]),dict(op='spawn',id=name,view=name,argv=['/file-global','hold-verified',name],stdout='/output/held-'+name+'.csv',ready=True)]
  commands.append(dict(op='prepare_global',name='bad-seek',module=versions['global']['module'],bindings=[dict(binding('global'),source=str(baseline[1]))],expect_errno=-91))
  def phase(name,seek,mode):return dict(op='exec',argv=['/file-global','verified-phase',name,str(seek),str(mode)],stdout='/output/global-'+name+'.csv')
  commands += [phase('before',0,0),dict(op='prepare_global',name='global-seek',module=versions['global']['module'],bindings=[binding('global')]),phase('prepared',0,0),dict(op='switch_global',**{'from':0,'to':1}),phase('fault',7,1),
   dict(op='exec',view='fault',argv=['/bin/busybox','false'],expect_errno=-130),dict(op='exec',view='peer',argv=['/bin/busybox','true']),dict(op='close_view',name='fault'),dict(op='close_view',name='peer'),dict(op='status',name='fault'),dict(op='status',name='peer'),
   phase('retry',7,2),dict(op='switch_global',**{'from':1,'to':0}),phase('restored',0,2),dict(op='close_global'),dict(op='exec',argv=['/file-global','unload',versions['global']['module']],stdout='/output/global-unload.csv'),phase('unloaded',0,2)]
  for name in ['fault','peer']:
   commands += [dict(op='exec',argv=['/file-global','stop-verified',name]),dict(op='join',id=name),dict(op='status',name=name,release_wait_ms=5000)]
   if name=='fault':commands.append(dict(op='status',name='peer'))
 else:
  prepared=dict(op='prepare',name='private-seek',backend='verified' if verified_private else 'native',bindings=[private] if verified_private else [binding('private')],**({} if verified_private else dict(module=versions['private']['module'])))
  commands += [prepared,dict(op='spawn',id='held',view='private-seek',argv=['/file-global','hold'],stdout='/output/held.csv',ready=True),dict(op='close_view',name='private-seek')]
  commands.append(dict(op='prepare_global',name='bad-write',module=versions['global']['module'],bindings=[dict(binding('global'),source=str(baseline[1]))],expect_errno=-91))
  def phase(name,error):return dict(op='exec',argv=['/file-global','phase',name,str(error)],stdout='/output/global-'+name+'.csv')
  commands += [phase('before',0),dict(op='prepare_global',name='global-write',module=versions['global']['module'],bindings=[binding('global')]),phase('prepared',0),dict(op='switch_global',**{'from':0,'to':1}),phase('linked',5),dict(op='switch_global',**{'from':1,'to':0}),phase('restored',0),dict(op='close_global'),dict(op='exec',argv=['/file-global','unload',versions['global']['module']],stdout='/output/global-unload.csv'),phase('unloaded',0),dict(op='status',name='private-seek'),dict(op='exec',argv=['/file-global','stop']),dict(op='join',id='held')]
  if not verified_private:commands.append(dict(op='exec',argv=['/file-global','unload',versions['private']['module']],stdout='/output/private-unload.csv'))
  commands.append(dict(op='status',name='private-seek',release_wait_ms=5000))
 plan=w/'session.json';plan.write_text(json.dumps(dict(commands=commands),indent=2))
 guest_work=w/'link';attempt=0
 while guest_work.exists():attempt+=1;guest_work=w/('link-'+str(attempt))
 files=['--file','file-global='+str(w/'file-global')]
 for row in versions.values():files+=['--file',row['module']+'.ko='+str(row['path'])]
 link=[sys.executable,ROOT/'tools/rt.py','object-link','--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--effects-reader',a.effects_reader.resolve()]
 run('object-link',link+['--mode','mixed-comparison' if verified_private else 'verified-comparison' if mixed else 'native-comparison','--plan',plan,'--work',guest_work,'--out',out/'run',*files])
 if a.protected_check:
  protected=[dict(op='baseline',function=versions['global']['function'],source=str(baseline[0])),dict(op='exec',argv=['/bin/busybox','insmod','/'+versions['global']['module']+'.ko']),dict(op='prepare_global',name='global-write',module=versions['global']['module'],bindings=[binding('global')],expect_errno=-95)]
  plan=w/'protected.json';plan.write_text(json.dumps(dict(commands=protected),indent=2))
  run('protected-check',link+['--mode','protected','--plan',plan,'--work',w/'protected-link','--out',out/'protected','--file',versions['global']['module']+'.ko='+str(versions['global']['path'])])


if __name__=='__main__':main()
