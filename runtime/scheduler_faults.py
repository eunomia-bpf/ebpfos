"""Finish a task-local loop fault trial after a retained direct rejection."""
import gzip,json,os,shlex,subprocess,sys
from pathlib import Path
from runtime.pipeline import ROOT,guest
from runtime.source_module import compile_callbacks


def finish(a):
 w=a.work.resolve();out=a.out.resolve()
 if a.backend!='verified' or not a.loop_fault or not a.scope_plugin or not a.loop_plugin:
  raise ValueError('fault phase requires verified loop source and both compiler plugins')
 first=out/'scheduler-policy'
 if gzip.decompress((first/'controller.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('direct verifier attempt did not complete')
 refusal=json.loads(gzip.decompress((first/'direct-loop.json.gz').read_bytes()))
 if not refusal['stock_verifier_attempted'] or refusal['load_errno']>=0 or refusal['kernel_publications']!=0:raise ValueError('checks require an actual unbound direct rejection')
 def run(label,argv,cwd=None,env=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,env=env,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));print(label,q.returncode,flush=True);q.check_returncode();return q.stdout
 checked=w/'checked-code';checked.mkdir();root='__x64_sys_sched_yield'
 scoped=checked/'scoped.bc';guarded=checked/'guarded.bc'
 source=w/'direct-loop/direct-loop-0.optimized.bc';env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image_btf.resolve()))
 run('task-fault-scope',['opt-18','-load-pass-plugin='+str(a.scope_plugin.resolve()),'-passes=ebpfos-task-fault-scope<'+root+'>,verify',source,'-o',scoped],env=env)
 run('task-loop-check',['opt-18','-load-pass-plugin='+str(a.loop_plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,verify',scoped,'-o',guarded],env=env)
 for path in [scoped,guarded]:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 compiled=compile_callbacks(effects=[guarded],root=root,driver=a.driver.resolve(),btf=a.image_btf.resolve(),work=checked,out=out/'checked-code',run=run,entry_section='syscall',prefix_name='checked-loop')[0]
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 run('fault-controller',['clang++-18','-static','-O2','-std=c++17',*includes,'-I/usr/lib/llvm-18/include',ROOT/'runtime/host/scheduler_policy.cpp',a.libbpf.resolve(),*libraries,'-lelf','-lz','-lzstd','-o',w/'fault-controller'])
 files={'scheduler-policy':w/'fault-controller','manager.o':w/'manager.o','policy.o':w/'callback-0.o','loop.o':Path(compiled['object']),'functions.tsv':w/'functions.tsv','declaration.json':w/'declaration.json',**{name+'.json':w/(name+'.json') for name in ['original','policy','write','loop']}}
 snapshots=out/'checked-files';snapshots.mkdir()
 for name,path in files.items():(snapshots/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 for name in ['runtime/scheduler_faults.py','runtime/host/scheduler_faults.h','runtime/host/scheduler_policy.cpp','tools/componentizer/idioms/checked_compile_scope.h','tools/componentizer/idioms/checked_loop_backedges.h','tools/componentizer/idioms/checked_task_fault.h']:(snapshots/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 launch='/scheduler-policy 1 '+str(a.iterations)+' verified-fault > /output/policy.csv 2> /output/policy.err\necho $? > /output/controller.rc\n'
 guest(w/'checked-guest',out/'checked',a.image.resolve(),files,launch,'scheduler-policy',memory_mib=1024,timeout_seconds=180)
 status=gzip.decompress((out/'checked/scheduler-policy/controller.rc.gz').read_bytes()).decode().strip()
 print(json.dumps(dict(controller_rc=status,scope='compiler loop-budget fault; selected task only')))
 if status!='0':raise RuntimeError('checked loop fault controller failed; raw output retained')
