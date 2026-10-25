"""Prepare task-scoped measurements with one shared named service and observer."""
from pathlib import Path
import gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
R=Path(__file__).resolve().parents[3];H=Path(__file__).resolve().parent;STATE=R/'.build/wk-whole-kernel/framework-task-evolution-current.json'
resume='--finish'in sys.argv
if resume:
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build']);revision=s['revision'];image=Path(s['image']);assert not(raw/'consumed-inputs.zip').exists(),'consumed executables must not be overwritten'
else:
 assert not STATE.exists(),'preserve actual attempt'
 from datetime import datetime,timezone
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=R/'results'/('wk-framework-task-evolution-'+stamp);build=R/'.build/wk-whole-kernel'/raw.name;raw.mkdir();build.mkdir()
 revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();image=R/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
 s=dict(raw=str(raw),build=str(build),revision=revision,image=str(image),phase='host preparation; no guest claim',preparation_begin_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW));STATE.write_text(json.dumps(s))
 (H/'analysis.md').write_text('# Shared task-scoped evolution measurement\n\nRaw: `'+str(raw.relative_to(R))+'/`. Preparation in progress;no execution or benefit claimed. The shared client asks the named task service to exec selected children;an unselected client forks a peer. Native Linux is the separate baseline. The already-linked mmap source remains the target;no scheduler trial.\n')
def pack(name,data):
 p=raw/(name+'.json.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
def command(name,args):
 args=list(map(str,args));start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW);p=subprocess.run(args,cwd=R,capture_output=True);elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start
 (raw/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW')).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode();return elapsed
start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
if not resume:
 # Restore only the retained SDK; canonical IR/BTF/images are never copied.
 with zipfile.ZipFile(R/'results/wk-framework-evolution-20261018T102848Z/replay-inputs.zip')as z:
  for info in z.infolist():
   if not info.filename.startswith('build/sdk/'):continue
   path=build/info.filename.removeprefix('build/');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(info.filename));path.chmod((info.external_attr>>16)&0o777 or 0o644)
 with zipfile.ZipFile(R/'results/rt-task-derive-20261017-01/inputs.zip')as z:
  for dest,name in [('v0.o','users/v0-f2.o'),('fields.tsv','users/f2.fields'),('image-link','compiler-tools/image-link-current'),('field-relocate','compiler-tools/field-relocate-current')]:
   path=build/dest;path.write_bytes(z.read(name));path.chmod(0o755 if '.'not in dest else 0o644)
 # Capture a complete committed cold-controller tree,then overlay this step's
 # observer change. Foreign task-service work is not consumed or committed.
 source=build/'source';paths=subprocess.check_output(['git','ls-tree','-r','--name-only',revision,'--','runtime/host','runtime/link/host','experiments/rt-live','tools/componentizer/idioms'],cwd=R,text=True).splitlines()
 for relative in paths:
  if Path(relative).suffix not in ['.h','.cpp','.c','.py']:continue
  p=source/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',revision+':'+relative],cwd=R))
 for relative in ['runtime/link/host/entry_observer.h','runtime/link/host/function_measure.cpp','experiments/rt-live/ondemand_observe.h','experiments/rt-live/function_entries_observe.h','experiments/rt-live/entry_counts.bpf.c']:
  p=source/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/relative).read_bytes())
 source_unit=R/'results/rt-catalog8459-20261016-01/artifacts/__x64_sys_mmap/component-final.bc';source_image=R/'results/rt-catalog8459-20261016-01/execution-image/vmlinux'
 command('source-relocate',[build/'image-link',source_unit,source_image,image.with_name('vmlinux'),build/'original-linked.bc'])
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 command('specializer-build',['clang++-18','-O1',*flags,'-std=c++17',R/'tools/componentizer/component_link/guarded_specialize.cpp','-o',build/'specialize'])
 command('propose',[build/'specialize',build/'original-linked.bc','__x64_sys_mmap','load:0','0',build/'proposal.bc',build/'composition.json'])
 command('proposal-opt',['opt-18','-passes=default<O2>',build/'proposal.bc','-o',build/'proposal-opt.bc'])
 command('proposal-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',build/'proposal-opt.bc','-o',build/'v1.o'])
 for v in [0,1]:(build/f'catalog-v{v}.json').write_text(json.dumps([dict(function='__x64_sys_mmap',module='mm',status='emitted',object=f'/v{v}.o',fields='/fields.tsv')]))
 sdk=build/'sdk';command('named-runtime-build',[sys.executable,'tools/rt.py','build','--sites',build/'catalog-v0.json','--sdk',sdk/'kernel-source','--libbpf',sdk/'libbpf/libbpf.a','--authority',sdk/'tools/field_authority.o','--authority-load',sdk/'tools/field_authority_load.o','--work',build/'runtime','--out',raw/'build','--source',source/'experiments/rt-live','--independent'])
 command('measurement-build',[sys.executable,'tools/rt.py','measure','build','--work',build/'measure','--out',raw/'build'])
 includes=['-I'+str(sdk/'kernel-source'/d)for d in ['include/uapi','tools/include','tools/lib']]
 sys.path.insert(0,str(R));from runtime.measure.measurement_build import build_count_observer
 build_count_observer(build,raw/'build',sdk/'kernel-source',source/'experiments/rt-live')
 for n in ['libsqlite3.so.0','libc.so.6','libm.so.6','ld-linux-x86-64.so.2']:(build/n).write_bytes((Path('/usr/lib/x86_64-linux-gnu')/n).read_bytes())
with zipfile.ZipFile(R/'results/rt-policy-conflict-20261017-01/sqlite-amalgamation-3450100.zip')as z:
 (build/'sqlite3.h').write_bytes(z.read(next(n for n in z.namelist()if n.endswith('/sqlite3.h'))))
command('workload-build-header'if resume else'workload-build',['clang-18','-O2','-Wall','-Wextra','-I'+str(build),H/'workload.c',build/'libsqlite3.so.0','-Wl,-rpath,/','-o',build/'workload'])
elapsed=(time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-s['preparation_begin_ns'])if 'preparation_begin_ns'in s else sum(json.loads(gzip.decompress(p.read_bytes()).split(b'\n',1)[0]).get('elapsed_ns',0)for p in raw.glob('*.log.gz'));(build/'known-cost.ns').write_text(str(elapsed)+'\n');pack('setup',dict(elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',scope='complete current preparation wall if origin recorded; otherwise sum actual command durations including initial header refusal;unrecorded intake/repair gaps,historical bodies/images andcurrent boot/counted transport excluded'))
plan=dict(scope='task',native_peer=True,functions=['__x64_sys_mmap'],clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=4,warmups=1,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name=n,argv=['/ld-linux-x86-64.so.2','--library-path','/','/workload',n,'@OUTPUT@'])for n in ['sqlite','pairs']],evolution=dict(proposal='proposal',reference='original',workload='sqlite',future_jobs=100,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(H/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(build/'sample-plan.json').write_text(json.dumps([dict(function='__x64_sys_mmap',slot=0,result_bits=0,scalar_differential=False)]))
files={n:str(build/n)for n in ['v0.o','v1.o','fields.tsv','catalog-v0.json','catalog-v1.json','plan.json','known-cost.ns','workload','observer.o','sample-plan.json','libsqlite3.so.0','libm.so.6','libc.so.6','ld-linux-x86-64.so.2']};files.update({'function-link':str(build/'runtime/controller'),'manager.o':str(build/'runtime/task_views.bpf.o'),'function-measure':str(build/'measure/function-measure')})
session=dict(image=str(image),files=files,controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=600)
(H/'session.json').write_text(json.dumps(session,indent=2)+'\n');s.update(phase='prepared; zero KVM claim',setup_ns=elapsed);STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)
