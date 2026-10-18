#!/usr/bin/env python3
"""Matched real BusyBox applications at two already-linked inner functions."""
from pathlib import Path
import argparse,csv,datetime,gzip,json,os,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/pipe-exec-global-current.json'
BUILD=ROOT/'.build/wk-pipe-exec-global-current'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07'
TARGETS={'pipe':('round_pipe_size',ROOT/'results/rt-image-intake-20261017-01/batch-05/artifacts/round_pipe_size',0,65536),'exec':('set_dumpable',ROOT/'results/rt-cpu-arrivals-20261017-01/artifacts/set_dumpable',1,1)}
def pack(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes)else json.dumps(v).encode(),mtime=0))
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000
def command(raw,label,argv,env=None):
 args=list(map(str,argv));begin=time.monotonic_ns();q=subprocess.run(args,cwd=ROOT,capture_output=True,env=env);elapsed=time.monotonic_ns()-begin;pack(raw/(label+'.json.gz'),json.dumps(dict(argv=args,rc=q.returncode,wall_ns=elapsed)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3500:])
 return elapsed
def archive(raw):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in sorted(BUILD.rglob('*')):
   if not p.is_file()or 'guests'in p.parts or '__pycache__'in p.parts:continue
   assert p.name not in ['vmlinux','bzImage'];z.write(p,str(p.relative_to(BUILD)))
  for p in HERE.glob('*'):
   if p.suffix in ['.py','.cpp']:z.write(p,'readers/'+p.name)
  # Borrowed SDK link inputs are small rebuild/replay dependencies,not canonical
  # IR,BTF or images. Keep their actual bytes before retiring our build tree.
  for name in ['tools/field_authority.o','tools/field_authority_load.o','libbpf/libbpf.a']:
   z.write(SDK/name,'sdk/'+name)
  for directory in ['include/uapi','tools/include','tools/lib/bpf']:
   for p in sorted((SDK/'kernel-source'/directory).rglob('*')):
    if p.is_file()and p.suffix in ['.h','.c']:z.write(p,'sdk/kernel-source/'+str(p.relative_to(SDK/'kernel-source')))
def prepare(resume=False):
 if resume:
  s=json.loads(STATE.read_text());raw=Path(s['raw']);pin=s['revision'];assert not(raw/'kvm').exists()
  if(raw/'controller-build.json.gz').exists():
   if not(raw/'initial-controller-build.json.gz').exists():
    (raw/'controller-build.json.gz').rename(raw/'initial-controller-build.json.gz');pack(raw/'initial-controller.cpp.gz',(BUILD/'controller.cpp').read_bytes())
 else:
  if STATE.exists()or BUILD.exists():raise RuntimeError('Preserve previous scope')
  raw=ROOT/'results'/('wk-pipe-exec-global-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir();BUILD.mkdir();pin=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();s=dict(raw=str(raw),build=str(BUILD),revision=pin,image=str(IMAGE),phase='preparation; no new execution claims');STATE.write_text(json.dumps(s))
 (HERE/'analysis.md').write_text(f'''# Global pipe and exec application trials\n\nRaw:`{raw.relative_to(ROOT)}/`. Preparation only;zero new guest verdict,application benefit or linking credit. The two real source originals round_pipe_size and set_dumpable already occur in the checked linked union. Previous per-process publications refuse ENOENT,so these are explicitly **global** trials through the ordinary native-entry framework. They do not complete the per-process specialization goal. No sched_ext/struct_ops hook applies to these inner file/exec helpers. Native Linux is the baseline;kernel source,verifier,JIT and budgets stay unchanged.\n\nThe agent manually proposes the already host-checked guarded scalar specializations:pipe argument0=65536,exec argument1=1. Every unequal input retains the original body and argument-producing effects. Both original/revised units are rebound through existing image/field linkers,optimized with the same O2 recipe and independently loaded before cold ABI/context publication. Actual source,tool and controller inputs are compressed;canonical IR,BTF and images stay in place.\n\nBefore outcomes,the application/decision recipe is fixed. Twelve repetitions per phase use native/original/native/proposed/native,with the order reversed in a second treatment guest and a separate native-only guest. Pipe work is unmodified BusyBox tar creation/extraction through a65536-byte pipe,16 deterministic16384-byte files;every extracted byte is checked after the application wall. Exec work is an unmodified BusyBox shell running100 external BusyBox true commands. Each application span includes pipe/fork/exec/wait costs but excludes validation and cold loading. The same CLOCK_MONOTONIC_RAW source prices application,4096-call syscall windows,global request/receipt walls,qualification and complete guest round separately. Controls include4096/65536/invalid pipe sizes and dumpability0/1. CPU0 stays pinned;actual TSC readback is required.\n\nA treatment keeps only if at least9/12 paired proposed jobs beat the faster native neighbors and unchanged code by5%,median gain is5% or more,and projected savings over100 remaining jobs exceed measured guest qualification. Otherwise native stays selected. All100 remaining jobs execute under that decision. Counted-only guests use2 repetitions/2 future jobs and cannot keep;their entry observers never price costs. This is a bounded two-proposal experiment,not an automated search or a general global-pause bound. No full-image census is started.\n''')
 # Use only committed runtime code,with its original relative include layout.
 paths=subprocess.check_output(['git','ls-tree','-r','--name-only',pin,'--','experiments/rt-live','tools/kvm_guest.py','tools/componentizer/idioms/field_authority.h'],text=True).splitlines()
 for name in paths:
  if Path(name).suffix not in ['.h','.c','.cpp','.py','.sh']:continue
  p=BUILD/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',pin+':'+name]))
 with zipfile.ZipFile(ROOT/'results/rt-task-derive-20261017-01/inputs.zip')as z:
  for name,member in [('image-link','compiler-tools/image-link-current'),('field-relocate','compiler-tools/field-relocate-current')]:
   p=BUILD/name;p.write_bytes(z.read(member));p.chmod(0o755)
 # Actual existing generic ABI/site tools,not a manufactured site report.
 with zipfile.ZipFile(ROOT/'results/wk-entry-abi-refresh-20261018T005052Z/replay-inputs.zip')as z:
  for name,member in [('entry-abi','entry-abi-current'),('entry-points','tools/entry-points-emitted')]:
   p=BUILD/name
   if p.is_symlink():p.unlink()
   p.write_bytes(z.read(member));p.chmod(0o755)
 if(BUILD/'entry-abi-fixed').exists():
  (BUILD/'entry-abi').write_bytes((BUILD/'entry-abi-fixed').read_bytes());(BUILD/'entry-abi').chmod(0o755)
 source=BUILD/'source/experiments/rt-live';includes=['-I'+str(SDK/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']]
 (BUILD/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes())
 libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 defines=['-DRT_ENTRY_CAPACITY=16','-DRT_INDEPENDENT_OBJECTS']
 command(raw,'manager-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*defines,*includes,'-I/usr/include/x86_64-linux-gnu','-c',source/'function_entries.bpf.c','-o',BUILD/'manager.o'])
 command(raw,'observer-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*defines,*includes,'-I/usr/include/x86_64-linux-gnu','-c',source/'entry_counts.bpf.c','-o',BUILD/'observer.o'])
 command(raw,'controller-build',['clang++-18','-static','-O2','-std=c++17',*defines,*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',SDK/'tools/field_authority.o',SDK/'tools/field_authority_load.o',SDK/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',BUILD/'controller'])
 command(raw,'counted-controller-build',['clang++-18','-static','-O2','-std=c++17','-DWK_APPLICATION_COUNTS',*defines,*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',SDK/'tools/field_authority.o',SDK/'tools/field_authority_load.o',SDK/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',BUILD/'controller-counted'])
 # Existing generic LLVM compiler;unchanged product source and host controls.
 (BUILD/'specialize.cpp').write_bytes(subprocess.check_output(['git','show',pin+':tools/componentizer/component_link/guarded_specialize.cpp']))
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 command(raw,'specializer-build',['clang++-18','-O1',*flags,'-std=c++17',BUILD/'specialize.cpp','-o',BUILD/'specialize'])
 command(raw,'compiler-controls',['python3',ROOT/'tools/componentizer/component_link/test_guarded_specialize.py'],dict(os.environ,GUARDED_SPECIALIZE_TOOL=str(BUILD/'specialize')))
 linked={r['function']:r for r in csv.DictReader((ROOT/'experiments/wk-whole-kernel/linked-coverage/functions.csv').open())};selected=[]
 for target,(name,base,arg,value)in TARGETS.items():
  assert name in linked;w=BUILD/target;w.mkdir(exist_ok=True);source_image=ROOT/'results/rt-cpu-arrivals-20261017-01/execution-image/vmlinux'
  command(raw,target+'-image-link',[BUILD/'image-link',base/'component-final.bc',source_image,IMAGE.with_name('vmlinux'),w/'original.bc'])
  command(raw,target+'-fields',[BUILD/'field-relocate',source_image,IMAGE.with_name('vmlinux'),base/'fields.tsv',w/'fields.tsv',w/'field-types.csv'])
  elapsed=command(raw,target+'-compose',[BUILD/'specialize',w/'original.bc',name,arg,value,w/'proposed.bc',w/'composition.json'])
  (w/'members').write_text(name+'\n')
  for v,unit in [(0,w/'original.bc'),(1,w/'proposed.bc')]:
   command(raw,target+'-opt-'+str(v),['opt-18','-passes=default<O2>',unit,'-o',w/f'v{v}.bc'])
   command(raw,target+'-emit-'+str(v),['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',w/f'v{v}.bc','-o',w/f'v{v}.o'])
   command(raw,target+'-entry-abi-'+str(v),[BUILD/'entry-abi',w/f'v{v}.bc',IMAGE.with_name('vmlinux'),w/'members',w/f'abi-v{v}.json'])
  # stdout is the ordinary site's complete JSON,kept alongside command logs.
  args=[str(BUILD/'entry-points'),str(IMAGE.with_name('vmlinux')),str(w/'abi-v0.json'),str(w/'v0.o')];q=subprocess.run(args,capture_output=True);pack(raw/(target+'-entry-site.json.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);assert not q.returncode,q.stderr
  report=json.loads(q.stdout);assert len(report['entries'])==1 and report['entries'][0]['status']=='prepared',report;(w/'site.json').write_bytes(q.stdout)
  (w/'sample-plan.json').write_text(json.dumps([dict(function=name,slot=0,result_bits=64,scalar_differential=False)]))
  selected.append(dict(target=target,function=name,argument=arg,constant=value,composition_wall_ns=elapsed,source=str(base.relative_to(ROOT)),linked_sources=linked[name]['evidence_sources'],per_process_publication='previous ENOENT; global scope only'))
 table('targets',selected);archive(raw);s.update(phase='prepared; no new KVM result');STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)
def run(target,arm):
 s=json.loads(STATE.read_text());raw=Path(s['raw']);label=target+'-'+arm
 if(raw/'kvm'/label).exists():raise RuntimeError('Preserve actual arm')
 sys.path.insert(0,str(BUILD/'source/experiments/rt-live'));from component_run import guest
 files={n:BUILD/n for n in ['controller','manager.o','observer.o']};files.update({n:BUILD/target/n for n in ['v0.o','v1.o','fields.tsv','site.json','sample-plan.json']})
 if arm=='counted':files['controller']=BUILD/'controller-counted'
 launch=f'/bin/busybox --install -s /bin\n/bin/busybox mkdir -p /tmp\n/controller {target} '+('native'if arm=='native'else'counted'if arm=='counted'else'active')+' '+('reverse'if arm=='reverse'else'forward')+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 pack(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns();guest(BUILD/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600);p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None
 pack(raw/(label+'-attempt.json.gz'),dict(target=target,arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-begin));print(label,'rc',rc,flush=True)
 if rc:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--resume-host',action='store_true');p.add_argument('--target',choices=TARGETS);p.add_argument('--arm',choices=['native','forward','reverse','counted']);a=p.parse_args()
 if a.prepare or a.resume_host:prepare(a.resume_host)
 elif a.target and a.arm:run(a.target,a.arm)
 else:p.error('choose preparation or target/arm')
