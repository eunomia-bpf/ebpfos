"""Build source-derived Linux file operations and compare native object binding."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
from runtime.pipeline import ROOT
from runtime.native_build import compiler_command


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole');p.add_argument('--rounds',type=int,default=10)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
  return q.stdout
 if a.rounds<2:p.error('at least two alternating rounds required')
 source=a.kernel_source.resolve()/'drivers/char/mem.c';recipe=a.kernel_build.resolve()/'drivers/char/.mem.o.cmd'
 original=source.read_text();before='static loff_t null_lseek(struct file *file, loff_t offset, int orig)\n{\n\treturn file->f_pos = 0;\n}'
 if original.count(before)!=1:raise ValueError('Linux null_lseek definition changed')
 sources=[];effects=[]
 for name in ['same','seven','write','abi']:
  after=before.replace('static loff_t','loff_t')
  if name=='seven':after=after.replace('return file->f_pos = 0;','file->f_pos = 0;\n\treturn 7;')
  if name=='write':after=after.replace('file->f_pos = 0','file->f_pos = 17')
  unit=original.replace(before,after)
  if name=='abi':
   # Keep the real fops initializer type-correct; this separate deliberately
   # wrong root tests the kernel constructor rather than a C diagnostic.
   unit=original.replace('null_lseek','rt_saved_null_lseek')+'\nint null_lseek(struct file *file, loff_t offset, int orig) { return 0; }\n'
  changed=w/(name+'.c');changed.write_text(unit);sources.append(changed)
  bc=w/(name+'.bc');effects.append(bc)
  run(name+'-source',[*compiler_command(recipe),'-O1','-fno-discard-value-names','-emit-llvm','-c',changed,'-o',bc],cwd=a.kernel_build.resolve())
  for artifact in [changed,bc]:(out/(artifact.name+'.gz')).write_bytes(gzip.compress(artifact.read_bytes()))
 extractor=w/'native-version';run('native-tool',['sh',ROOT/'tools/componentizer/component_link/build-native-version.sh',extractor])
 roots=w/'roots.txt';roots.write_text('null_lseek\n');module_work=w/'versions'
 run('native-build',[sys.executable,ROOT/'tools/rt.py','native-build','--build',a.kernel_build.resolve(),'--source-tree',a.kernel_source.resolve(),'--recipe',recipe,'--extractor',extractor,'--out',module_work,'--roots',roots,'--module','rt_file_versions','--pahole',a.pahole,*[word for path in sources for word in ['--source',path]]])
 versions=json.loads((module_work/'versions.json').read_text())['versions']
 for path in module_work.iterdir():
  if path.suffix in ['.json','.gz','.ko','.bc']:
   (out/('native-'+path.name+('' if path.suffix=='.gz' else '.gz'))).write_bytes(path.read_bytes() if path.suffix=='.gz' else gzip.compress(path.read_bytes()))
 run('native-symbols',['llvm-nm-18','-S','--size-sort',module_work/'rt_file_versions.ko'])
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('workload',['clang-18','-static','-O2',*includes,'-I'+str(ROOT),ROOT/'tests/object-views/native_workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'native-workload'])
 for name in ['runtime/native_object_check.py','runtime/include/object_selection.h','tests/object-views/native_workload.c']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 commands=[dict(op='baseline',function='null_lseek',source=str(effects[0])),dict(op='exec',argv=['/bin/busybox','insmod','/rt_file_versions.ko']),dict(op='exec',argv=['/bin/busybox','cat','/proc/modules'],stdout='/output/modules-before.txt')]
 for index,name in enumerate(['same','seven','write','abi']):
  target=versions[index]['entries'][0]['target']
  commands.append(dict(op='prepare',name=name,module='rt_file_versions',bindings=[dict(function='null_lseek',replacement=target,source_function='null_lseek',source=str(effects[index if name!='abi' else 0]))],expect_errno=-91 if name in ['write','abi'] else 0))
 commands.append(dict(op='spawn',id='held',view='seven',argv=['/native-workload','hold'],stdout='/output/held.csv',ready=True))
 for round_id in range(a.rounds):
  for label in (['global','same'] if round_id%2==0 else ['same','global']):
   command=dict(op='exec',argv=['/native-workload','0'],stdout='/output/'+label+'-'+str(round_id)+'.csv')
   if label=='same':command['view']='same'
   commands.append(command)
 commands += [dict(op='close_view',name='same'),dict(op='close_view',name='seven'),dict(op='exec',argv=['/native-workload','pinned'],stdout='/output/pinned.csv'),dict(op='exec',argv=['/native-workload','release']),dict(op='join',id='held'),dict(op='exec',argv=['/native-workload','unload'],stdout='/output/unload.csv'),dict(op='exec',argv=['/native-workload','0'],stdout='/output/after.csv')]
 plan=w/'session.json';plan.write_text(json.dumps(dict(commands=commands),indent=2)+'\n')
 run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode','native-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--work',w/'link','--out',out/'run','--file','native-workload='+str(w/'native-workload'),'--file','rt_file_versions.ko='+str(module_work/'rt_file_versions.ko')])


if __name__=='__main__':main()
