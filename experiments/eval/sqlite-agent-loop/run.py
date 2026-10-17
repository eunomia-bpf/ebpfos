#!/usr/bin/env python3
"""One agent-authored legal flag proposal; priced per-process SQLite trials."""
from pathlib import Path
import argparse,csv,datetime,gzip,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-sqlite-agent-current';STATE=ROOT/'.build/wk-whole-kernel/sqlite-agent-current.json'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
BORROW=ROOT/'results/rt-policy-conflict-20261017-01/profile-confirm-inputs.zip'
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b,mtime=0))
def command(raw,label,argv):
 begin=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),capture_output=True);elapsed=time.monotonic_ns()-begin
 packed(raw/(label+'.json.gz'),json.dumps(dict(argv=list(map(str,argv)),rc=q.returncode,wall_ns=elapsed)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode()[-5000:])
 return elapsed
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000
def archive(raw):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(BUILD.rglob('*')):
   if p.is_file()and not p.is_symlink()and not any(n in p.relative_to(BUILD).parts for n in ['guests','readback','old-readback','__pycache__'])and p.name not in ['shared.db','frozen-reader.py','old-application-reader.py']:z.write(p,str(p.relative_to(BUILD)))
  for p in HERE.glob('*'):
   if p.suffix in ['.py','.cpp','.c']:z.write(p,'published-source/'+str(p.relative_to(ROOT)))
def prepare():
 if STATE.exists()or BUILD.exists():raise RuntimeError('Preserve earlier attempt')
 raw=ROOT/'results'/('wk-sqlite-agent-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir();BUILD.mkdir()
 revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();s=dict(raw=str(raw),build=str(BUILD),revision=revision,phase='preparation; no guest result');STATE.write_text(json.dumps(s))
 (HERE/'analysis.md').write_text(f'''# Priced agent trial of a read-only mapping proposal\n\nRaw:`{raw.relative_to(ROOT)}/`. Preparation only;no new guest admission,execution or benefit claim. One agent-authored pure policy adds only MAP_POPULATE to existing PROT_READ/MAP_SHARED mappings. The real source mmap entry,original Linux validation and all other arguments remain. The existing generic bounded-bit LLVM composer and kernel verifier still check the actual program. This uses RT's already measured legal proposal;it adds a keep/rollback decision and full remaining-work cost,not a new policy-performance discovery.\n\nBefore observation,the decision rule is fixed:32 paired blocks of native/original/native/proposed/native(counterbalanced order),at least75% of blocks and median5%faster than the faster native neighbors and unchanged root,plus projected savings over256 remaining batches exceeding complete guest qualification time. Otherwise restore native. The complete256 remaining batches run under that decision. Separate native-only guests,forward/reverse treatment replicas and counted-only diagnostics keep clock and input contracts matched. Counted diagnostics use2 blocks/2 remaining batches and cannot keep a proposal. Both the8-scan and100-indexed-request subjects use the same unmodified SQLite3.45.1 library and67,268,608-byte immutable database;the co-running other workload always remains native. CLOCK_MONOTONIC_RAW prices application,selection,rollback,qualification and controller round separately. Host compilation/KVM invocation costs remain separate.\n\nThe database has16,384 rows with3,500-byte payloads and the retained unix-none/immutable configuration because FILE_LOCKING is absent. Every query/count/checksum and assigned CPU must match;two blocking pipe gates synchronize each batch. This one memory component is already linked;no new unique function,arbitrary inner-function task routing,closed compiled dependency graph,global pause bound or sched_ext baseline is claimed. Pipe/exec refusals from the preceding application study remain open. The earlier acceptance PoC8 remains closed/unaccepted;this is the separately requested real-application agent-loop experiment.\n''')
 with zipfile.ZipFile(BORROW)as z:
  for n in z.namelist():
   if n.startswith('source/')and '__pycache__'not in n:
    p=BUILD/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
   if n.startswith('guest/')and (n.split('/')[-1].startswith('lib')or n.split('/')[-1]in ['ld-linux-x86-64.so.2','shared.db','task-manager.o','observer.o','fields.tsv']):
    (BUILD/n.split('/')[-1]).write_bytes(z.read(n))
  (BUILD/'original.bc').write_bytes(z.read('compiler/original.bc'))
  header=next(n for n in z.namelist()if n.endswith('/include/sqlite3.h'));(BUILD/'sqlite3.h').write_bytes(z.read(header))
 source=BUILD/'source/experiments/rt-live'
 # The confirmation archive predates the explicit library guard. Use the
 # committed client/library form; never try an outer main macro around it.
 (source/'policy-conflict/applications.cpp').write_bytes(subprocess.check_output(['git','show',revision+':experiments/rt-live/policy-conflict/applications.cpp']))
 (source/'task_view_trial.h').write_bytes(subprocess.check_output(['git','show',revision+':experiments/rt-live/task_view_trial.h']))
 (BUILD/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes())
 # Rebuild the real revised root through the common product composer.
 p=BUILD/'composer.cpp';p.write_bytes(subprocess.check_output(['git','show',revision+':tools/componentizer/component_link/call_argument_policy.cpp']))
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 command(raw,'composer-build',['clang++-18','-O1',*flags,'-std=c++17',p,'-o',BUILD/'composer'])
 command(raw,'composer-controls',['python3',ROOT/'tools/componentizer/component_link/test_call_argument_policy.py',BUILD/'composer'])
 command(raw,'policy-build',['clang-18','-target','bpf','-O1','-emit-llvm','-c',source/'policy-conflict/policies.c','-o',BUILD/'policy.bc'])
 command(raw,'compose',[BUILD/'composer',BUILD/'original.bc',BUILD/'policy.bc','__x64_sys_mmap','__ebpfos_native_packet_ksys_mmap_pgoff',3,BUILD/'proposal.bc',BUILD/'composition.json','readonly_shared_prefault','--or-mask=32768'])
 for v,ir in [(0,BUILD/'original.bc'),(1,BUILD/'proposal.bc')]:
  command(raw,'matched-opt-'+str(v),['opt-18','-passes=default<O2>',ir,'-o',BUILD/f'matched-v{v}.bc'])
  command(raw,'emit-'+str(v),['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',BUILD/f'matched-v{v}.bc','-o',BUILD/f'v{v}.o'])
 (BUILD/'task-components.json').write_text(json.dumps([[dict(function='__x64_sys_mmap',object=f'/v{v}.o',fields='/fields.tsv')]for v in range(2)]))
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 command(raw,'controller-build',['clang++-18','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=16','-DRT_INDEPENDENT_OBJECTS',*['-I'+str(sdk/'kernel-source'/n)for n in ['include/uapi','tools/include','tools/lib']],'-I/usr/lib/llvm-18/include','-I'+str(BUILD),'-I'+str(source),BUILD/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a','-L/usr/lib/llvm-18/lib','-lLLVMSupport','-lLLVMDemangle',BUILD/'libsqlite3.so.0','-lrt','-ldl','-lm','-lz','-lzstd','-ltinfo','-lxml2','-lelf','-o',BUILD/'controller'])
 archive(raw);table('preparation',[dict(function='__x64_sys_mmap',compiler_controls=19,blocks=32,remaining_batches=256,scan_requests_per_batch=8,indexed_requests_per_batch=100,guest_runs=0,raw=str(raw.relative_to(ROOT)))])
 table('borrowed-inputs',[dict(role='immutable derived SQLite database and frozen application/source/library closure',archive=str(BORROW.relative_to(ROOT)),member='guest/shared.db',database_bytes=(BUILD/'shared.db').stat().st_size),dict(role='execution kernel read in place',archive=str(IMAGE.relative_to(ROOT)),member='not copied',database_bytes=0)])
 s['phase']='prepared; zero guest claims';STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)
def run(subject,arm):
 s=json.loads(STATE.read_text());raw=Path(s['raw']);label=subject+'-'+arm
 if(raw/'kvm'/label).exists():raise RuntimeError('Preserve actual attempt')
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from component_run import guest
 names=['controller','v0.o','v1.o','task-components.json','task-manager.o','observer.o','fields.tsv','shared.db','ld-linux-x86-64.so.2']+[p.name for p in BUILD.glob('lib*')if p.is_file()]
 files={n:BUILD/n for n in names};mode='native'if arm=='native'else'counted'if arm.endswith('counted')else'compiled';order='reverse'if arm=='reverse'else'forward'
 if arm=='input-counted':files['controller']=BUILD/'controller-inputs';files['observer.o']=BUILD/'observer-inputs.o'
 launch=f'/bin/busybox sha256sum /shared.db > /output/database-before\n/ld-linux-x86-64.so.2 --library-path / /controller {mode} {order} {subject} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n/bin/busybox sha256sum /shared.db > /output/database-after\n'
 packed(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns()
 guest(BUILD/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None
 packed(raw/(label+'-attempt.json.gz'),json.dumps(dict(subject=subject,arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-begin)).encode());print(label,'rc',rc,flush=True)
 if rc:raise SystemExit(1)
def prepare_inputs():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);old=(BUILD/'controller').read_bytes()
 if(raw/'pricing-controller.zip').exists():raise RuntimeError('Preserve previous diagnostic preparation')
 with zipfile.ZipFile(raw/'pricing-controller.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for n in ['controller','controller.cpp']:z.write(BUILD/n,n)
 (BUILD/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes())
 argv=json.loads(gzip.decompress((raw/'controller-build.json.gz').read_bytes()).decode().split('\n',1)[0])['argv']
 check=[str(BUILD/'controller-check')if x==str(BUILD/'controller')else x for x in argv];command(raw,'pricing-byte-check-build',check)
 assert(BUILD/'controller-check').read_bytes()==old,'pricing controller changed; preserve and investigate'
 counted=[str(BUILD/'controller-inputs')if x==str(BUILD/'controller')else x for x in argv];counted.insert(1,'-DWK_SQLITE_POLICY_INPUTS');command(raw,'input-controller-build',counted)
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 (BUILD/'observe.bpf.c').write_bytes((HERE/'observe.bpf.c').read_bytes())
 command(raw,'input-observer-build',['clang-18','-target','bpf','-mcpu=v4','-O2','-g',*['-I'+str(sdk/'kernel-source'/n)for n in ['include/uapi','tools/include','tools/lib']],'-I/usr/include/x86_64-linux-gnu','-c',BUILD/'observe.bpf.c','-o',BUILD/'observer-inputs.o'])
 archive(raw);table('diagnostic-controls',[dict(check='pricing controller byte-identical after conditional observer addition',passed=True,bytes=len(old),new_KVM_calls=0)])
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--prepare-inputs',action='store_true');p.add_argument('--subject',choices=['scan','lookup']);p.add_argument('--arm',choices=['native','forward','reverse','counted','input-counted']);a=p.parse_args()
 if a.prepare:prepare()
 elif a.prepare_inputs:prepare_inputs()
 elif a.subject and a.arm:run(a.subject,a.arm)
 else:p.error('choose preparation or subject/arm')
