#!/usr/bin/env python3
"""Matched original/specialized source root; canonical kernel inputs stay in place."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-loaded-scalar-current'
STATE=ROOT/'.build/wk-whole-kernel/loaded-scalar-current.json'
IMAGE=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
SOURCE=ROOT/'results/rt-catalog8459-20261016-01/artifacts/__x64_sys_sched_get_priority_max/component-final.bc'
ROOT_NAME='__x64_sys_sched_get_priority_max'
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b,mtime=0))
def command(raw,label,argv):
 start=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),capture_output=True);elapsed=time.monotonic_ns()-start
 packed(raw/(label+'.json.gz'),json.dumps(dict(argv=list(map(str,argv)),rc=q.returncode,wall_ns=elapsed)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode()[-5000:])
 return elapsed
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def archive(raw):
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(BUILD.rglob('*')):
   if p.is_file()and 'guests'not in p.relative_to(BUILD).parts:z.write(p,str(p.relative_to(BUILD)))
  for p in [HERE/'run.py',HERE/'controller.cpp',HERE/'report.py',ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c',ROOT/'tools/componentizer/component_link/test_guarded_specialize.py']:
   z.write(p,'published-source/'+str(p.relative_to(ROOT)))
def prepare():
 if STATE.exists()or BUILD.exists():raise RuntimeError('Preserve existing attempt')
 raw=ROOT/'results'/('wk-loaded-scalar-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir();BUILD.mkdir()
 state=dict(raw=str(raw),build=str(BUILD),image=str(IMAGE),revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),phase='host preparation; no guest result');STATE.write_text(json.dumps(state))
 (HERE/'analysis.md').write_text(f'''# Guarded specialization of an existing syscall body\n\nRaw:`{raw.relative_to(ROOT)}/`. Host preparation only;no new guest admission,execution or speedup claim. Already-linked `sched_get_priority_max` contains its complete source switch logic. A generic LLVM transform guards the first existing scalar load at0,extracts/clones/inlines its closed continuation and preserves every unequal input. No new read,unchecked process assumption,native computational fallback or verifier change. Both versions receive the same image binding and O2 pipeline.\n\nThe requested experiment3 measures whole-syscall cost and unmodified BusyBox `chrt -m` batch latency on two co-running pinned groups;only group0 selects the two versions. Native/original/native/revised/native brackets,reverse-order replica and a separate counted guest keep timing and execution evidence separate. CLOCK_MONOTONIC prices calls,application work and selection APIs separately. A selection API wall is not a global pause bound. Native Linux on the same L1 kernel is the oracle; sched_ext is not an equivalent hook for this POSIX range query. This does not complete the outstanding memory/file/exec evolution targets or revive the closed PoC8.\n''')
 with zipfile.ZipFile(ROOT/'results/rt-task-derive-20261017-01/inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('users/source/')or n in ['users/task-manager.o','users/observer.o']:
    p=BUILD/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  for tool,member in [('image-link','compiler-tools/image-link-current'),('field-relocate','compiler-tools/field-relocate-current')]:
   p=BUILD/tool;p.write_bytes(z.read(member));p.chmod(0o755)
 for name,origin in [('chrt','/usr/bin/chrt'),('libc.so.6','/usr/lib/x86_64-linux-gnu/libc.so.6'),('ld-linux-x86-64.so.2','/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2')]:
  (BUILD/name).write_bytes(Path(origin).read_bytes())
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 (BUILD/'guarded_specialize.cpp').write_bytes((ROOT/'tools/componentizer/component_link/guarded_specialize.cpp').read_bytes())
 command(raw,'specialize-build',['clang++-18','-O1',*flags,'-std=c++17',BUILD/'guarded_specialize.cpp','-o',BUILD/'specialize'])
 command(raw,'host-controls',['env','GUARDED_SPECIALIZE_TOOL='+str(BUILD/'specialize'),'python3',ROOT/'tools/componentizer/component_link/test_guarded_specialize.py'])
 source_image=ROOT/'results/rt-catalog8459-20261016-01/execution-image/vmlinux'
 command(raw,'image-link',[BUILD/'image-link',SOURCE,source_image,IMAGE.with_name('vmlinux'),BUILD/'image-linked.bc'])
 command(raw,'field-relocate',[BUILD/'field-relocate',source_image,IMAGE.with_name('vmlinux'),SOURCE.with_name('fields.tsv'),BUILD/'fields.tsv',BUILD/'field-types.csv'])
 elapsed=command(raw,'compose',[BUILD/'specialize',BUILD/'image-linked.bc',ROOT_NAME,'load:0',0,BUILD/'proposal.bc',BUILD/'composition.json'])
 for v,ir in [(0,BUILD/'image-linked.bc'),(1,BUILD/'proposal.bc')]:
  command(raw,'opt-'+str(v),['opt-18','-passes=default<O2>',ir,'-o',BUILD/f'matched-v{v}.bc'])
  command(raw,'emit-'+str(v),['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',BUILD/f'matched-v{v}.bc','-o',BUILD/f'v{v}.o'])
 (BUILD/'task-components.json').write_text(json.dumps([[dict(function=ROOT_NAME,object=f'/v{v}.o',fields='/fields.tsv')]for v in range(2)]))
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07';source=BUILD/'users/source/experiments/rt-live'
 (BUILD/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes())
 argv=['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=16','-DRT_INDEPENDENT_OBJECTS',*['-I'+str(sdk/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']],'-I/usr/lib/llvm-18/include','-I'+str(source),BUILD/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a','-L/usr/lib/llvm-18/lib','-lLLVMSupport','-lLLVMDemangle','-lrt','-ldl','-lm','-lz','-lzstd','-ltinfo','-lxml2','-lelf','-lz','-lzstd','-o',BUILD/'controller']
 command(raw,'controller-build',argv);archive(raw)
 table('preparation',[dict(function=ROOT_NAME,selector='load:0',constant=0,composition_ns=elapsed,host_controls=9,native_effect_pairs=82020,guest_runs=0,raw=str(raw.relative_to(ROOT)))])
 table('inputs',[dict(role=role,path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)for role,p in [('image',IMAGE),('source',SOURCE),('controller',BUILD/'controller'),('original',BUILD/'v0.o'),('specialized',BUILD/'v1.o'),('compiler',BUILD/'specialize')]])
 state['phase']='host prepared; no guest results';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)
def run(arm):
 state=json.loads(STATE.read_text());raw=Path(state['raw']);label=arm
 if(raw/'kvm'/label).exists():raise RuntimeError('Preserve actual attempt')
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from component_run import guest
 files={n:BUILD/n for n in ['controller','v0.o','v1.o','fields.tsv','task-components.json','chrt','libc.so.6','ld-linux-x86-64.so.2']};files.update({n:BUILD/'users'/n for n in ['task-manager.o','observer.o']})
 mode='native'if arm.startswith('native')else arm
 launch=f'/bin/busybox --install -s /bin\n/ld-linux-x86-64.so.2 --library-path / /chrt --version > /output/application-version\n/controller {mode} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
 packed(raw/(label+'-launch.sh.gz'),launch.encode());start=time.monotonic_ns()
 guest(BUILD/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None
 packed(raw/(label+'-attempt.json.gz'),json.dumps(dict(arm=arm,controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-start)).encode());print(label,'rc',rc,flush=True)
 if rc:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--arm',choices=['native','native-util','forward','reverse','counted']);a=p.parse_args()
 if a.prepare:prepare()
 elif a.arm:run(a.arm)
 else:p.error('choose --prepare or --arm')
