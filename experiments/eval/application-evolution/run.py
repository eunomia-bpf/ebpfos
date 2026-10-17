#!/usr/bin/env python3
"""Three already-linked targets; preserve each failed arm and continue other targets."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-application-evolution-current'
STATE=ROOT/'.build/wk-whole-kernel/application-evolution-current.json'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
TARGETS={
 'memory':('__x64_sys_mmap',ROOT/'results/rt-catalog8459-20261016-01/artifacts/__x64_sys_mmap/component-final.bc',None,None),
 'pipe':('round_pipe_size',ROOT/'results/rt-image-intake-20261017-01/batch-05/artifacts/round_pipe_size/component-final.bc',0,65536),
 'exec':('set_dumpable',ROOT/'results/rt-cpu-arrivals-20261017-01/artifacts/set_dumpable/component-final.bc',1,1)}
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b,mtime=0))
def command(raw,label,argv):
 start=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),capture_output=True);end=time.monotonic_ns()
 packed(raw/(label+'.json.gz'),json.dumps(dict(argv=list(map(str,argv)),rc=q.returncode,wall_ns=end-start)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode()[-4000:])
 return end-start
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def prepare(resume=False):
 if STATE.exists()and not resume:raise RuntimeError('Preserve previous study; do not overwrite')
 if resume:
  state=json.loads(STATE.read_text());raw=Path(state['raw']);assert not(raw/'kvm').exists()
  failed=raw/'controller-build.json.gz'
  if failed.exists():failed.rename(raw/'initial-controller-name-collision.json.gz')
 else:
  name='wk-application-evolution-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/name;raw.mkdir();BUILD.mkdir(exist_ok=True)
  state=dict(build=str(BUILD),raw=str(raw),image=str(IMAGE),revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),phase='preparing; zero guest results')
 STATE.write_text(json.dumps(state));(HERE/'analysis.md').write_text(f'''# Three hook-free application evolution candidates\n\nRaw:`{raw.relative_to(ROOT)}/`. Preparation only;no new verification,execution or benefit claim. The targets are already in the checked global-entry union:[mmap memory allocation,pipe-size rounding,exec dumpability](targets.csv). They do not have sched_ext/struct_ops policy hooks;native Linux is the baseline. New task-context loads are still required. Source bodies,authority tables and kernel validation remain.\n\nThe agent proposes the existing mmap address-hint policy and ordinary LLVM guarded specialization of pipe-size65536 and exec scalar1. Every unequal scalar input executes the original body;there is no unchecked per-process assumption. The memory hint retains Linux mapping validation and every other argument. These are bounded manually proposed candidates,not an automated search. A candidate is kept only if every same-process application bracket beats both native neighbors and unchanged code by5%,with identical outputs and actual engagement. Otherwise it rolls back. Kernel/verifier/JIT/budgets unchanged.\n\nTwo co-running process groups use the same inputs;only group0 selects an original or revised one-export view. Group1 remains native. Native-only boots retain the same labels. SQLite3.45.1 uses a private unix-none/DELETE database on guest tmpfs because FILE_LOCKING is absent;8192 rows,128-byte payloads,eight checked scans and integrity_check. A pipe streaming client checks16 one-MiB pipelines;each requests a65536-byte pipe once. The exec application runs100 unchanged BusyBox true commands. Each of5 phases has3 repetitions of each application per group. Separate10000-call windows measure mmap+munmap pairs,pipe-size fcntl or prctl;these are whole syscalls,not isolated binding cost. One CLOCK_MONOTONIC source measures every span. Selection/restore,round wall and application work remain separate. A separate counted boot is excluded from pricing.\n\nThe earlier task-applications native sort fault stays failed. This is a different declared application mix without sort,not a repaired result. No new full-image census is started. Canonical IR/BTF/images stay in place;derived inputs and raw outputs are compressed. Analysis and key CSVs are pushed before rebuildable units retire.\n''')
 with zipfile.ZipFile(ROOT/'results/rt-task-derive-20261017-01/inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('users/source/')or n in ['users/task-manager.o','users/observer.o']:
    p=BUILD/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  for tool,member in [('image-link','compiler-tools/image-link-current'),('field-relocate','compiler-tools/field-relocate-current')]:
   p=BUILD/tool;p.write_bytes(z.read(member));p.chmod(0o755)
 with zipfile.ZipFile(ROOT/'results/rt-policy-conflict-20261017-01/sqlite-amalgamation-3450100.zip')as z:
  member=next(n for n in z.namelist()if n.endswith('/sqlite3.h'));(BUILD/'sqlite3.h').write_bytes(z.read(member))
 for name in ['libsqlite3.so.0','libc.so.6','libm.so.6','ld-linux-x86-64.so.2']:(BUILD/name).write_bytes((Path('/usr/lib/x86_64-linux-gnu')/name).read_bytes())
 (BUILD/'apps.c').write_bytes((HERE/'apps.c').read_bytes());(BUILD/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes())
 command(raw,'applications-build',['gcc','-O2','-Wall','-Wextra','-I'+str(BUILD),BUILD/'apps.c','/usr/lib/x86_64-linux-gnu/libsqlite3.so.0','-Wl,-rpath,/','-o',BUILD/'applications'])
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07';source=BUILD/'users/source/experiments/rt-live'
 argv=['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=16','-DRT_INDEPENDENT_OBJECTS',*['-I'+str(sdk/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']],'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a','-L/usr/lib/llvm-18/lib','-lLLVMSupport','-lLLVMDemangle','-lrt','-ldl','-lm','-lz','-lzstd','-ltinfo','-lxml2','-lelf','-lz','-lzstd','-o',BUILD/'controller']
 command(raw,'controller-build',argv)
 (BUILD/'probe.cpp').write_bytes((HERE/'probe.cpp').read_bytes())
 command(raw,'probe-build',[str(BUILD/'probe.cpp')if str(x)==str(BUILD/'controller.cpp')else str(BUILD/'probe')if str(x)==str(BUILD/'controller')else x for x in argv])
 counted=[str(BUILD/'controller-counted')if str(x)==str(BUILD/'controller')else x for x in argv];counted.insert(1,'-DWK_APPLICATION_CHILD_LEDGER');command(raw,'input-counter-controller-build',counted)
 (BUILD/'observe.bpf.c').write_bytes((HERE/'observe.bpf.c').read_bytes())
 command(raw,'helper-input-observer-build',['clang-18','-target','bpf','-mcpu=v4','-O2','-g',*['-I'+str(sdk/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']],'-I/usr/include/x86_64-linux-gnu','-c',BUILD/'observe.bpf.c','-o',BUILD/'observer-inputs.o'])
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 for name in ['guarded_specialize.cpp','call_argument_policy.cpp']:
  p=BUILD/'source'/name;p.parent.mkdir(exist_ok=True)
  # Use committed common composer, never another lane's in-progress edits.
  p.write_bytes((ROOT/'tools/componentizer/component_link'/name).read_bytes()if name.startswith('guarded')else subprocess.check_output(['git','show',state['revision']+':tools/componentizer/component_link/'+name]))
  command(raw,name+'-build',['clang++-18','-O1',*flags,'-std=c++17',p,'-o',BUILD/('specialize'if name.startswith('guarded')else'composer')])
 (BUILD/'policy.c').write_bytes((ROOT/'experiments/rt-live/placement/policies.c').read_bytes())
 command(raw,'policy-build',['clang-18','-target','bpf','-O0','-Xclang','-disable-O0-optnone','-emit-llvm','-c',BUILD/'policy.c','-o',BUILD/'policy-stack.bc'])
 command(raw,'policy-ssa',['opt-18','-passes=mem2reg',BUILD/'policy-stack.bc','-o',BUILD/'policy.bc'])
 selected=[]
 linked={r['function']:r for r in csv.DictReader((ROOT/'experiments/wk-whole-kernel/linked-coverage/functions.csv').open())}
 for target,(root,base,index,value)in TARGETS.items():
  assert root in linked
  w=BUILD/target;w.mkdir()
  source_image=ROOT/('results/rt-catalog8459-20261016-01/execution-image/vmlinux'if target=='memory'else'results/rt-cpu-arrivals-20261017-01/execution-image/vmlinux')
  command(raw,target+'-image-link',[BUILD/'image-link',base,source_image,IMAGE.with_name('vmlinux'),w/'image-linked.bc'])
  command(raw,target+'-field-relocate',[BUILD/'field-relocate',source_image,IMAGE.with_name('vmlinux'),base.with_name('fields.tsv'),w/'fields.tsv',w/'field-types.csv'])
  if target=='memory':elapsed=command(raw,target+'-compose',[BUILD/'composer',w/'image-linked.bc',BUILD/'policy.bc',root,'__ebpfos_native_packet_ksys_mmap_pgoff',0,w/'proposal.bc',w/'composition.json','segregated'])
  else:elapsed=command(raw,target+'-compose',[BUILD/'specialize',w/'image-linked.bc',root,index,value,w/'proposal.bc',w/'composition.json'])
  for version,ir in [(0,w/'image-linked.bc'),(1,w/'proposal.bc')]:
   command(raw,target+'-matched-opt-'+str(version),['opt-18','-passes=default<O2>',ir,'-o',w/f'matched-v{version}.bc'])
   command(raw,target+'-emit-'+str(version),['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',w/f'matched-v{version}.bc','-o',w/f'v{version}.o'])
  manifest=[[dict(function=root,object=f'/v{v}.o',fields='/fields.tsv')]for v in range(2)];(w/'task-components.json').write_text(json.dumps(manifest))
  selected.append(dict(target=target,function=root,prior_link_sources=linked[root]['evidence_sources'],base_ir=str(base.relative_to(ROOT)),argument=index,constant=value,composition_wall_ns=elapsed,proposal='guarded exact scalar specialization'if target!='memory'else'existing pure address-hint policy'))
 table('targets',selected)
 inputs=[dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for role,p in [('execution image',IMAGE),('controller',BUILD/'controller'),('applications',BUILD/'applications'),('SQLite library',BUILD/'libsqlite3.so.0')]];table('inputs',inputs)
 state.update(phase='prepared; no new guest claims');STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
def run(target,arm):
 state=json.loads(STATE.read_text());raw=Path(state['raw']);w=Path(state['build']);label=target+'-'+arm
 if(raw/'kvm'/label).exists():raise RuntimeError('Refuse to overwrite an actual guest attempt')
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from component_run import guest
 files={n:w/n for n in ['controller','applications','libsqlite3.so.0','libc.so.6','libm.so.6','ld-linux-x86-64.so.2']}
 files.update({n:w/'users'/n for n in ['task-manager.o','observer.o']});files.update({n:w/target/n for n in ['v0.o','v1.o','fields.tsv','task-components.json']})
 mode='native'if arm.startswith('native')else'counted'if arm.endswith('counted')else'compiled';order='reverse'if arm.endswith('reverse')else'forward'
 if arm.startswith('joined-'):files['controller']=w/'controller-counted';files['observer.o']=w/'observer-inputs.o'
 if arm=='probe':files['controller']=w/'probe';launch=f'/controller {TARGETS[target][0]} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 else:launch=f'/bin/busybox --install -s /bin\n/controller {mode} {order} {target} {TARGETS[target][0]} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 packed(raw/(label+'-launch.sh.gz'),launch.encode());start=time.monotonic_ns();print('starting '+label,flush=True)
 guest(w/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 end=time.monotonic_ns();p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None
 packed(raw/(label+'-attempt.json.gz'),json.dumps(dict(target=target,arm=arm,controller_rc=rc,host_guest_round_wall_ns=end-start,completed_controller=rc==0,pricing_eligible=rc==0 and arm not in ['native','probe','counted','linked-counted','joined-counted'])).encode());print(label,'rc',rc,flush=True)
 if rc:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--resume-host',action='store_true');p.add_argument('--target',choices=TARGETS);p.add_argument('--arm',choices=['native','native-final','forward','reverse','counted','linked-forward','linked-reverse','linked-counted','joined-counted','joined-helper-counted','probe']);a=p.parse_args()
 if a.prepare or a.resume_host:prepare(a.resume_host)
 elif a.target and a.arm:run(a.target,a.arm)
 else:p.error('choose --prepare or --target/--arm')
