"""Exercise verifier-admitted file callbacks using the shared object linker."""
import argparse,gzip,hashlib,json,subprocess,sys
from pathlib import Path
from runtime.link.pipeline import ROOT


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',required=True)
 p.add_argument('--kernel-cflags',default='',help='KCFLAGS used for the diagnostic image and fixture module')
 p.add_argument('--build-module-image',action='store_true',help='enable modules in the supplied build and rebuild its bzImage for this test fixture')
 p.add_argument('--revocation',action='store_true',help='exercise failed-trial revocation with a queued callback and final code release')
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 fixtures=ROOT/'tests/object-views'
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,cwd=cwd)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])
  return q.stdout
 run('compiler-version',['clang-18','--version'])
 if a.build_module_image:
  config=a.kernel_build.resolve()/'.config'
  (out/'config-before.gz').write_bytes(gzip.compress(config.read_bytes()))
  run('module-config',[a.kernel_source.resolve()/'scripts/config','--file',config,'-e','MODULES','-e','MODULE_UNLOAD'])
  make=['make','-s','-C',a.kernel_source.resolve(),'O='+str(a.kernel_build.resolve()),'LLVM=-18','PAHOLE='+a.pahole,'KCFLAGS='+a.kernel_cflags]
  run('module-olddefconfig',make+['olddefconfig'])
  source=ROOT/'kernel/kernel/ebpfos/views.c'
  (a.kernel_source.resolve()/'kernel/ebpfos/views.c').write_bytes(source.read_bytes())
  header=ROOT/'kernel/kernel/ebpfos/function_views.h'
  (a.kernel_source.resolve()/'kernel/ebpfos/function_views.h').write_bytes(header.read_bytes())
  (out/'views.c.gz').write_bytes(gzip.compress(source.read_bytes()))
  makefile=ROOT/'kernel/kernel/ebpfos/Makefile'
  (a.kernel_source.resolve()/'kernel/ebpfos/Makefile').write_bytes(makefile.read_bytes())
  run('module-image',make+['-j8','bzImage','modules'])
  (out/'config-after.gz').write_bytes(gzip.compress(config.read_bytes()))
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('type-reader',['clang-18','-O2',*includes,ROOT/'tools/ownership/btf_header.c',a.libbpf.resolve(),'-lelf','-lz','-o',w/'btf-header'])
 (w/'native.h').write_bytes(run('native-types',[w/'btf-header',a.kernel_build.resolve()/'vmlinux','noop_llseek']))
 from runtime.native.native_build import compiler_command
 versions={name:{} for name in ['baseline','seven','nine','write']}
 for function,unit in [('noop_llseek','read_write'),('noop_fsync','libfs')]:
  source=a.kernel_source.resolve()/('fs/'+unit+'.c');recipe=a.kernel_build.resolve()/('fs/.'+unit+'.o.cmd')
  # Fixture edits stay in the actual Linux translation units, with the same
  # target and configuration. BPF lowering must not become a source effect.
  original=source.read_text()
  before=('loff_t noop_llseek(struct file *file, loff_t offset, int whence)\n{\n\treturn file->f_pos;\n}' if function=='noop_llseek' else 'int noop_fsync(struct file *file, loff_t start, loff_t end, int datasync)\n{\n\treturn 0;\n}')
  if original.count(before)!=1:raise ValueError('Linux test function changed: '+function)
  for name,delta in [('baseline',0),('seven',7),('nine',9),('write',0)]:
   after=before
   if name=='write' and function=='noop_fsync':after=before.replace('return 0;','file->f_pos = 17;\n\treturn 0;')
   elif delta:after=before.replace('return file->f_pos;','return file->f_pos + '+str(delta)+';').replace('return 0;','return '+str(delta)+';')
   changed=w/(unit+'-'+name+'.c');changed.write_text(original.replace(before,after))
   destination=w/(unit+'-'+name+'.bc');versions[name][function]=destination
   run(unit+'-'+name+'-source',compiler_command(recipe)+['-O1','-fno-discard-value-names','-iquote',source.parent,'-emit-llvm','-c',changed,'-o',destination],cwd=a.kernel_build.resolve())
   for artifact in [changed,destination]:(out/(artifact.name+'.gz')).write_bytes(gzip.compress(artifact.read_bytes()))
 for name,define in [('seven',['-DRT_DELTA=7']),('nine',['-DRT_DELTA=9']),('write',['-DRT_WRITE'])]:
  command=['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*define,'-I'+str(w)]
  # Keep the native ABI: whole-unit dead-argument elimination otherwise drops
  # initialization of ignored register arguments from the verifier entry call.
  run(name+'-frontend',command+['-Xclang','-disable-llvm-passes','-emit-llvm','-c',fixtures/'version.bpf.c','-o',w/(name+'.frontend.bc')])
  run(name+'-local-opt',['opt-18','-passes=sroa,mem2reg,simplifycfg,instcombine',w/(name+'.frontend.bc'),'-o',w/(name+'.object.bc')])
  run(name+'-object',['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',w/(name+'.object.bc'),'-o',w/(name+'.o')])
 for path in fixtures.iterdir():
  if path.is_file():(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 (out/'native.h.gz').write_bytes(gzip.compress((w/'native.h').read_bytes()))
 (out/'image.json.gz').write_bytes(gzip.compress(json.dumps(dict(image=str(a.image.resolve()),sha256=hashlib.sha256(a.image.read_bytes()).hexdigest(),scope='retained diagnostic image; module/config and file-view changes only')).encode()))
 run('workload',['cc','-static','-O2',fixtures/'workload.c','-o',w/'object-workload'])
 if a.revocation:run('retirement-workload',['cc','-static','-O2','-pthread',fixtures/'retirement.c','-o',w/'object-retirement'])
 modules=w/'modules';modules.mkdir(exist_ok=True);(modules/'device.c').write_bytes((fixtures/'device.c').read_bytes());(modules/'Makefile').write_text('obj-m += rt_object.o\nrt_object-y := device.o\n')
 (modules/'commands.h').write_bytes((fixtures/'commands.h').read_bytes())
 run('module',['make','-s','-C',a.kernel_source.resolve(),'O='+str(a.kernel_build.resolve()),'LLVM=-18','PAHOLE='+a.pahole,'KCFLAGS='+a.kernel_cflags,'M='+str(modules),'modules'])
 commands=[dict(op='baseline',function=function,source=str(versions['baseline'][function])) for function in ['noop_llseek','noop_fsync']]
 for name in ['seven','nine','write']:
  commands.append(dict(op='prepare',name=name,bindings=[dict(function=function,object=str(w/(name+'.o')),source=str(versions[name][function])) for function in ['noop_llseek','noop_fsync']],expect_errno=-91 if name=='write' else 0))
 commands.append(dict(op='exec',argv=['/bin/busybox','insmod','/rt_object.ko']))
 if a.revocation:
  commands += [dict(op='spawn',id='held',view='seven',argv=['/object-retirement','hold'],stdout='/output/held.csv',ready=True),
   dict(op='exec',view='seven',argv=['/object-retirement','fault'],stdout='/output/fault.csv',rollback_on_failure=True,expect_errno=-10),
   dict(op='exec',view='seven',argv=['/object-retirement','7'],expect_errno=-130),
   dict(op='exec',view='nine',argv=['/object-retirement','9'],stdout='/output/peer.csv'),
   dict(op='exec',argv=['/object-retirement','0'],stdout='/output/global.csv'),
   dict(op='close_view',name='seven'),dict(op='status',name='seven'),
   dict(op='exec',argv=['/object-retirement','release']),dict(op='join',id='held'),
   dict(op='status',name='seven',release_wait_ms=5000),
   dict(op='exec',argv=['/object-retirement','0'],stdout='/output/after.csv'),
   dict(op='close_view',name='nine'),dict(op='status',name='nine',release_wait_ms=5000)]
 else:
  for name,value in [('seven',7),('nine',9)]:
   commands.append(dict(op='spawn',id=name,view=name,argv=['/object-workload',str(value),name],stdout='/output/'+name+'.csv'))
  commands += [dict(op='exec',argv=['/object-workload','0','global'],stdout='/output/global.csv'),dict(op='join',id='seven'),dict(op='join',id='nine')]
 plan=w/'session.json'
 plan.write_text(json.dumps(dict(commands=commands)))
 files=['--file','object-workload='+str(w/'object-workload'),'--file','rt_object.ko='+str(modules/'rt_object.ko')]
 if a.revocation:files+=['--file','object-retirement='+str(w/'object-retirement')]
 run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode','verified-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--work',w/'link'/out.name,'--out',out/'run',*files])


if __name__=='__main__':main()
