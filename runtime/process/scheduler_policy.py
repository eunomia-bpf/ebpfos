"""Compile and trial a declared sched_yield policy for selected tasks."""
import argparse,gzip,json,os,shutil,subprocess,sys
from pathlib import Path
from runtime.link.pipeline import ROOT,guest
from runtime.native.native_build import compiler_command
from tools.componentizer.effects.contract import static_link_flags

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','image-btf','symbols','libbpf','pahole','declaration','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--from-phase',choices=['source','fault'],default='source');p.add_argument('--scope-plugin',type=Path);p.add_argument('--loop-plugin',type=Path)
 p.add_argument('--loop-fault',action='store_true');p.add_argument('--backend',choices=['native','verified'],default='native');p.add_argument('--driver',type=Path)
 p.add_argument('--resume',action='store_true');p.add_argument('--rounds',type=int,default=5);p.add_argument('--iterations',type=int,default=400)
 a=p.parse_args()
 if a.from_phase=='fault':
  from runtime.process.scheduler_faults import finish
  return finish(a)
 w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 if not 1<=a.rounds<=10 or not 1<=a.iterations<=10000:p.error('rounds or iterations outside the measured workload limits')
 declaration=json.loads(a.declaration.read_text())['effects_extension']
 (w/'declaration.json').write_text(json.dumps(declaration));(out/'declaration.json.gz').write_bytes(gzip.compress((w/'declaration.json').read_bytes()))
 def run(label,argv,cwd=None,env=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,env=env,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  print(label,q.returncode,flush=True);q.check_returncode();return q.stdout
 # Use a private build copy for ordinary module preparation; borrowed inputs
 # stay read-only. vmlinux must be the image's actual BTF base for split BTF.
 build=w/'build'
 if not (a.resume and build.is_dir()):shutil.copytree(a.kernel_build.resolve(),build,symlinks=True)
 source=a.kernel_source.resolve();recipe=build/'kernel/sched/.build_policy.o.cmd'
 run('module-prepare',['make','-s','-C',source,'O='+str(build),'LLVM=-18','PAHOLE='+str(a.pahole.resolve()),'modules_prepare'])
 shutil.copyfile(a.image_btf.resolve(),build/'vmlinux')
 # Supply the actual kernel exports once, through ordinary Kbuild's primary
 # input. Passing the same table as EXTRA_SYMBOLS duplicates every export.
 shutil.copyfile(a.symbols.resolve(),build/'Module.symvers')
 reader=w/'effects';run('effects-tool',['python3', ROOT/'tools/compiler.py', 'effects', 'build',reader])
 if a.backend=='native':
  extractor=w/'native-version';run('native-tool',['python3', ROOT/'tools/compiler.py', 'component-link', 'build-native-version',extractor])
 elif not a.driver:p.error('--backend verified requires --driver')
 original='SYSCALL_DEFINE0(sched_yield)\n{\n\tdo_sched_yield();\n\treturn 0;\n}'
 units={}
 definitions=[('original',None),('policy','return 0;'),('write','sched_rr_timeslice = 1;\n\treturn 0;')]
 if a.loop_fault:
  if a.backend!='verified':p.error('--loop-fault requires the verified backend')
  definitions.append(('loop','for (;;) {}'))
 for name,body in definitions:
  directory=w/name;shutil.copytree(source/'kernel/sched',directory,dirs_exist_ok=a.resume)
  c=directory/'syscalls.c';text=c.read_text()
  if text.count(original)!=1:raise ValueError('original sched_yield source changed')
  if body is not None:c.write_text(text.replace(original,'SYSCALL_DEFINE0(sched_yield)\n{\n\t'+body+'\n}'))
  frontend=w/(name+'.frontend.bc');promoted=w/(name+'.promoted.bc');effect=w/(name+'.bc')
  run(name+'-frontend',[*compiler_command(recipe),'-Xclang','-disable-llvm-passes','-fno-discard-value-names','-emit-llvm','-c',directory/'build_policy.c','-o',frontend],cwd=build)
  run(name+'-locals',['opt-18','-passes=sroa,mem2reg,simplifycfg',frontend,'-o',promoted])
  # The proposed body has no helpers. Ordinary optimization exposes that
  # fact through Linux's generated syscall wrappers without erasing original
  # scheduler calls from the baseline's source report.
  if name=='original':shutil.copyfile(promoted,effect)
  else:run(name+'-optimize',['opt-18','-passes=default<O2>',promoted,'-o',effect])
  report=w/(name+'.json');run(name+'-effects',[reader,'--input',effect,'--function','__x64_sys_sched_yield','--shared-state','--linux-primitives','--output',report]);units[name]=report
  for path in [c,frontend,promoted,effect,report]:
   (out/(name+'-'+path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 if a.backend=='native':
  roots=w/'roots';roots.write_text('__x64_sys_sched_yield\n');module=w/'module'
  run('native-build',[sys.executable,ROOT/'tools/rt.py','native-build','--build',build,'--source-tree',source,'--recipe',recipe,'--roots',roots,'--source',w/'policy/build_policy.c','--extractor',extractor,'--pahole',a.pahole.resolve(),'--module','rt_yield_policy','--out',module],env={k:v for k,v in os.environ.items() if k!='KBUILD_EXTRA_SYMBOLS'})
  for path in module.iterdir():
   if path.is_file() and path.suffix in ['.ko','.bc','.json','.tsv']:(out/('module-'+path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
  backend_files={'rt_yield_policy.ko':module/'rt_yield_policy.ko','functions.tsv':module/'functions.tsv'}
 else:
  from runtime.link.source_module import compile_callbacks
  compiled=compile_callbacks(effects=[w/'policy.bc'],root='__x64_sys_sched_yield',driver=a.driver.resolve(),btf=a.image_btf.resolve(),work=w,out=out,run=run,entry_section='syscall')[0]
  manifest=w/'functions.tsv';manifest.write_text('__x64_sys_sched_yield\t'+compiled['compiled_function']+'\t'+compiled['program']+'\n')
  backend_files={'policy.o':Path(compiled['object']),'functions.tsv':manifest}
 if a.loop_fault:
  direct=w/'direct-loop';direct.mkdir()
  compiled_loop=compile_callbacks(effects=[w/'loop.bc'],root='__x64_sys_sched_yield',driver=a.driver.resolve(),btf=a.image_btf.resolve(),work=direct,out=out/'direct-code',run=run,entry_section='syscall',prefix_name='direct-loop')[0]
  backend_files['loop.o']=Path(compiled_loop['object'])
 sys.path.insert(0,str(ROOT/'experiments/rt-live'))
 from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('manager',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,'-I/usr/include/x86_64-linux-gnu','-c',ROOT/'experiments/rt-live/task_views.bpf.c','-o',w/'manager.o'])
 libraries=static_link_flags()
 run('controller',['clang++-18','-static','-O2','-std=c++17',*includes,'-I/usr/lib/llvm-18/include',ROOT/'runtime/link/host/scheduler_policy.cpp',a.libbpf.resolve(),*libraries,'-lelf','-lz','-lzstd','-o',w/'scheduler-policy'])
 files={'scheduler-policy':w/'scheduler-policy','manager.o':w/'manager.o',**backend_files,'declaration.json':w/'declaration.json',**{name+'.json':path for name,path in units.items()}}
 for name,path in files.items():(out/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 for name in ['runtime/process/scheduler_policy.py','runtime/link/host/scheduler_policy.cpp','runtime/link/host/source_compatibility.h','runtime/link/source_module.py','tools/componentizer/effects/contract.h']:(out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 launch=('/bin/busybox insmod /rt_yield_policy.ko || exit 1\n' if a.backend=='native' else '')
 launch+=('/scheduler-policy '+str(a.rounds)+' '+str(a.iterations)+' '+('direct-loop' if a.loop_fault else a.backend)+' > /output/policy.csv 2> /output/policy.err\necho $? > /output/controller.rc\n')
 guest(w/'guest',out,a.image.resolve(),files,launch,'scheduler-policy',memory_mib=1024,timeout_seconds=180)
 status=gzip.decompress((out/'scheduler-policy/controller.rc.gz').read_bytes()).decode().strip()
 print(json.dumps(dict(controller_rc=status,trust='native module' if a.backend=='native' else 'stock verified eBPF',protected=False)))
 if status!='0':raise RuntimeError('scheduler policy guest controller failed; retained raw output')

if __name__=='__main__':main()
