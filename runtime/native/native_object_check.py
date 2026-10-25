"""Build source-derived Linux file operations and compare native object binding."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions,compile_units,compile_callbacks


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole');p.add_argument('--rounds',type=int,default=10)
 p.add_argument('--source-retirement',action='store_true',help='reload native code after its old source contracts retire')
 p.add_argument('--open-costs',action='store_true',help='compare open/close plus 1, 16 or 256 calls per file using identical global/private source')
 p.add_argument('--component',choices=['null','noop'],default='null',help='null_lseek on /dev/zero or read-only noop_llseek on /dev/urandom')
 p.add_argument('--backend',choices=['native','verified'],default='native')
 p.add_argument('--driver',type=Path,help='shared LLVM load driver, required for verified callbacks')
 p.add_argument('--image-btf',type=Path,help='running image BTF, required for verified callbacks')
 p.add_argument('--component-fields',action='store_true',help='submit original per-function source writes through the existing L1 component interface')
 p.add_argument('--effects-reader',type=Path,help='retained shared U source-effects executable')
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
  return q.stdout
 if a.rounds<2:p.error('at least two alternating rounds required')
 if a.backend=='verified' and (not a.driver or not a.image_btf or a.source_retirement or (a.component=='null' and not a.component_fields)):p.error('verified backend requires driver/image-btf; null needs component-fields; source-retirement tests native modules')
 if a.component_fields and a.backend!='verified':p.error('component-fields requires verified callbacks')
 root='noop_llseek' if a.component=='noop' else 'null_lseek';device='/dev/urandom' if a.component=='noop' else '/dev/zero'
 unit='fs/read_write' if a.component=='noop' else 'drivers/char/mem'
 source=a.kernel_source.resolve()/(unit+'.c');recipe=a.kernel_build.resolve()/str(Path(unit).parent)/('.'+Path(unit).name+'.o.cmd')
 original=source.read_text();before='loff_t noop_llseek(struct file *file, loff_t offset, int whence)\n{\n\treturn file->f_pos;\n}' if a.component=='noop' else 'static loff_t null_lseek(struct file *file, loff_t offset, int orig)\n{\n\treturn file->f_pos = 0;\n}'
 if original.count(before)!=1:raise ValueError('Linux '+root+' definition changed')
 units=[]
 names=['same','seven','write']+(['abi'] if a.component=='null' and a.backend=='native' else [])
 for name in names:
  after=before.replace('static loff_t','loff_t')
  if name=='seven':after=after.replace('return file->f_pos;','return file->f_pos + 7;') if a.component=='noop' else after.replace('return file->f_pos = 0;','file->f_pos = 0;\n\treturn 7;')
  if name=='write':after=after.replace('return file->f_pos;','file->f_pos = 17;\n\treturn file->f_pos;') if a.component=='noop' else after.replace('file->f_pos = 0','file->f_pos = 17')
  unit=original.replace(before,after)
  if name=='abi':
   # Keep the real fops initializer type-correct; this separate deliberately
   # wrong root tests the kernel constructor rather than a C diagnostic.
   unit=original.replace('null_lseek','rt_saved_null_lseek')+'\nint null_lseek(struct file *file, loff_t offset, int orig) { return 0; }\n'
  units.append((name,unit))
 if a.backend=='native':
  module_work,versions,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),recipe=recipe,root=root,module='rt_file_versions',units=units,work=w,out=out,run=run,pahole=a.pahole)
 else:
  _,effects=compile_units(build=a.kernel_build.resolve(),recipe=recipe,units=units,work=w,out=out,run=run)
  versions=compile_callbacks(effects=effects,root=root,driver=a.driver.resolve(),btf=a.image_btf.resolve(),work=w,out=out,run=run,entry_section='iter/task_file',native_file_input=True,native_entry_contracts=True)
  wrong_producer=compile_callbacks(effects=[effects[1]],root=root,driver=a.driver.resolve(),btf=a.image_btf.resolve(),work=w,out=out,run=run,entry_section='iter/task_file',prefix_name='wrong-producer',native_entry_contracts=True)[0]
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('workload',['clang-18','-static','-O2',*includes,'-I'+str(ROOT),'-DRT_OBJECT_PATH='+json.dumps(device),ROOT/'tests/object-views/native_workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'native-workload'])
 for name in ['runtime/native/native_object_check.py','runtime/link/include/object_selection.h','tests/object-views/native_workload.c']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 commands=[dict(op='baseline',function=root,source=str(effects[0]))]
 if a.backend=='native':commands += [dict(op='exec',argv=['/bin/busybox','insmod','/rt_file_versions.ko']),dict(op='exec',argv=['/bin/busybox','cat','/proc/modules'],stdout='/output/modules-before.txt')]
 else:commands.append(dict(op='prepare',name='wrong-producer',bindings=[dict(function=root,source_function=root,source=str(effects[1]),**wrong_producer,**(dict(component_fields=True) if a.component_fields else {}))],expect_errno=-13))
 for index,name in enumerate(names):
  binding=dict(function=root,source_function=root,source=str(effects[index if name!='abi' else 0]))
  if a.backend=='native':binding['replacement']=versions[index]['entries'][0]['target']
  else:binding.update(versions[index])
  if a.component_fields:binding['component_fields']=True
  commands.append(dict(op='prepare',name=name,bindings=[binding],expect_errno=-91 if name in ['write','abi'] else 0,**(dict(module='rt_file_versions') if a.backend=='native' else {})))
 if a.component=='noop':commands.append(dict(op='exec',view='seven',argv=['/native-workload','unrelated'],stdout='/output/unrelated.csv'))
 commands.append(dict(op='spawn',id='held',view='seven',argv=['/native-workload','hold'],stdout='/output/held.csv',ready=True))
 for round_id in range(a.rounds):
  for calls in ([1,16,256] if a.open_costs else [None]):
   for label in (['global','same'] if round_id%2==0 else ['same','global']):
    tag=('open-'+str(calls)+'-' if a.open_costs else '')+label+'-'+str(round_id)
    command=dict(op='exec',argv=['/native-workload','open-cost',str(calls),'512'] if a.open_costs else ['/native-workload','0'],stdout='/output/'+tag+'.csv')
    if label=='same':command['view']='same'
    commands.append(command)
 commands += [dict(op='close_view',name='same'),dict(op='close_view',name='seven')]
 if a.source_retirement or a.backend=='verified':commands.append(dict(op='status',name='seven'))
 if a.backend=='native':commands.append(dict(op='exec',argv=['/native-workload','pinned'],stdout='/output/pinned.csv'))
 commands += [dict(op='exec',argv=['/native-workload','release']),dict(op='join',id='held')]
 if a.backend=='native':commands.append(dict(op='exec',argv=['/native-workload','unload'],stdout='/output/unload.csv'))
 else:commands.append(dict(op='status',name='seven',release_wait_ms=5000))
 commands.append(dict(op='exec',argv=['/native-workload','0'],stdout='/output/after.csv'))
 if a.source_retirement:
  commands += [dict(op='status',name='seven',release_wait_ms=5000),dict(op='exec',argv=['/bin/busybox','insmod','/rt_file_versions.ko']),
   dict(op='prepare',name='seven',module='rt_file_versions',bindings=[dict(function=root,replacement=versions[1]['entries'][0]['target'],source_function=root,source=str(effects[1]))]),
   dict(op='exec',view='seven',argv=['/native-workload','7'],stdout='/output/reloaded.csv'),dict(op='close_view',name='seven'),
   dict(op='status',name='seven'),dict(op='exec',argv=['/native-workload','unload'],stdout='/output/reloaded-unload.csv'),dict(op='status',name='seven',release_wait_ms=5000)]
 plan=w/'session.json';plan.write_text(json.dumps(dict(commands=commands),indent=2)+'\n')
 run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode','native-comparison' if a.backend=='native' else 'verified-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--work',w/'link','--out',out/'run','--file','native-workload='+str(w/'native-workload'),*(['--file','rt_file_versions.ko='+str(module_work/'rt_file_versions.ko')] if a.backend=='native' else []),*(['--effects-reader',a.effects_reader.resolve()] if a.effects_reader else [])])


if __name__=='__main__':main()
