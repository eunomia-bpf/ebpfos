#!/usr/bin/env python3
"""Measure an observation-based refusal before source composition and admission."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile,subprocess,re,zipfile,time,shlex
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
ARMS=['full-forward','short-forward','short-reverse','full-reverse','shift-control','observed']
PROFILE_UNITS={a:(4096 if a.startswith('full-')else 64)for a in ARMS}
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
from component_run import write_serial_artifact
def raw_control_readback(w,r):
 nm=subprocess.check_output(['llvm-nm-18','--defined-only',str(w/'controller')],text=True)
 symbols=[line.split()[-1]for line in nm.splitlines()if any(name in line for name in ['shared_control','shared_work','shared_maps','shared_stamp','shared_call'])]
 assert symbols
 argv=['llvm-objdump-18','-d','--no-show-raw-insn','--disassemble-symbols='+','.join(symbols),str(w/'controller')]
 listing=subprocess.check_output(argv,text=True);task.packed(r/'raw-control-disassembly.txt.gz',listing.encode())
 calls=[line.strip()for line in listing.splitlines()if re.search(r'\bcallq?\s',line)];tls=[line.strip()for line in listing.splitlines()if '%fs:'in line or '%gs:'in line]
 task.packed(r/'raw-control-disassembly.json.gz',json.dumps(dict(argv=argv,symbols=symbols,calls=calls,tls=tls,scope='Diagnostic raw-control functions; clone assembly trampoline and parent libc excluded')).encode())
 assert not calls and not tls,'Shared-mm child must not enter libc or TLS'
def prepare():
 name='wk-task-agent-profile-size-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-profile-size-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 for name in ['v1.o','proposal.bc','policy.bc','obligations.json','composer']:(w/name).unlink(missing_ok=True)
 source=HERE/'controller.cpp'
 for file in [source,ROOT/'experiments/eval/agent-evolution/task-agent-preflight/controller.cpp',ROOT/'experiments/eval/agent-evolution/agent_preflight.h',ROOT/'experiments/eval/agent-evolution/task-agent-shared-mm/shared_control.h',ROOT/'experiments/rt-live/task_components.h',ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',ROOT/'experiments/eval/native_mmap_call.h',ROOT/'experiments/eval/agent-evolution/agent_payback.h',ROOT/'tools/componentizer/component_link/call_argument_policy.cpp',ROOT/'experiments/rt-live/component_artifact.h']:
  p=w/'source'/file.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,p)
 with zipfile.ZipFile(ROOT/'results/rt-mm-component-20261017-01/inputs.zip')as z:
  for member,target in [('build/multi/v1-f1.o','munmap.o'),('canonical/__x64_sys_munmap/fields.tsv','munmap-fields.tsv'),('build/multi/observer.o','observer.o')]:
   (w/target).write_bytes(z.read(member))
 versions=[[dict(function='__x64_sys_mmap',object='/v'+str(version%2)+'.o',fields='/fields.tsv'),dict(function='__x64_sys_munmap',object='/munmap.o',fields='/munmap-fields.tsv')]for version in range(6)]
 (w/'versions.json').write_text(json.dumps(versions))
 shutil.copyfile(ROOT/'experiments/rt-live/placement/policies.c',w/'policy.c')
 finish_preparation(w,r)
def finish_preparation(w,r):
 src=w/'source'/(HERE/'controller.cpp').relative_to(ROOT);build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv);raw_control_readback(w,r)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 task.command(r,'composer-build',['clang++-18','-O1',*flags,'-std=c++17',w/'source/tools/componentizer/component_link/call_argument_policy.cpp','-o',w/'composer'])
 task.command(r,'host-toolchain',['clang-18','--version'])
 task.packed(r/'plan.json.gz',json.dumps(dict(boots=6,arms=ARMS,primary_timing_boots=4,diagnostic_observed_boots=1,diagnostic_shift_control_boots=1,profile_units=PROFILE_UNITS,delivery_encodings=['binary buffered I/O'],admission_modes=['12 graphs only when proposed'],objective='fewer actual mmap calls; preflight requires observed native retries',qemu_stdio='-monitor none -serial stdio in both arms',exports_per_view=2,manifest_views=6,graphs_per_proposed_boot=12,graphs_per_declined_boot=0,copies=3,orders=[[0,1,2],[2,1,0]],native_episode_units=[65536,64],native_episode_modes=['N','N'],shared_mm=True,clone_flags='CLONE_VM|SIGCHLD',separate_process_groups=True,control='raw syscalls only; held native control; 64 units per window; no concurrent mmap work',qualification='three strict passing 4096-unit trials plus measured cost gate when proposed; skip source/load/qualification when preflight declines',live_proposal=True,charge='actual native profile, optional composition/delivery/admission once to first copy; actual useful work/qualification/select/restore; retirement once to last copy',excluded='installed composer and harness build, KVM startup, common backing/clone setup, native oracle windows',canonical_copies=0,cpus=4,memory_mib=2048)).encode())
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','composer','munmap.o','munmap-fields.tsv','observer.o','versions.json']:t.add(w/name,arcname=name)
 freeze_transport(w,r);task.source_archive(w,r);print(ROOT/'.build/wk-whole-kernel/task-agent-profile-size-current.json',flush=True)
def freeze_transport(w,r):
 # Freeze the actually used orchestration along with compilation sources.
 for file in [HERE/'run.py',HERE/'report.py',ROOT/'experiments/rt-live/component_run.py',*sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c']:
  target=w/'source'/file.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,target)

def arrival(w,r,arm):
 buffer=bytearray();handled=False
 def receive(process,data):
  nonlocal handled
  buffer.extend(data)
  while b'\n'in buffer:
   line,_,rest=buffer.partition(b'\n');buffer[:]=rest
   marker=b'WK_POLICY_PROFILE '
   if marker not in line:continue
   assert not handled,'Second proposal event';handled=True
   profile=json.loads(line.split(marker,1)[1]);assert profile['units']==profile['completed']==PROFILE_UNITS[arm] and profile['client']in ['L','N'] and profile['retries']==(PROFILE_UNITS[arm] if profile['client']=='L'else 0) and profile['mmap_calls']==PROFILE_UNITS[arm]+profile['retries']
   work=w/'arrivals'/arm;work.mkdir(parents=True);raw=r/'arrivals'/arm;raw.mkdir(parents=True)
   begin=time.monotonic_ns()
   task.packed(raw/'profile-event.json.gz',json.dumps(dict(profile=profile,host_begin_ns=begin,basis='Actual selected native profile; forced control may propose despite zero retries; heuristic is not policy search or LLM')).encode())
   task.command(raw,'policy-bpf-build',['clang-18','-target','bpf','-O0','-Xclang','-disable-O0-optnone','-emit-llvm','-c',w/'policy.c','-o',work/'policy-stack.bc'])
   task.command(raw,'policy-ssa',['opt-18','-passes=mem2reg',work/'policy-stack.bc','-o',work/'policy.bc'])
   task.command(raw,'proposal-compose',[w/'composer',task.BASE,work/'policy.bc','__x64_sys_mmap','__ebpfos_native_packet_ksys_mmap_pgoff','0',work/'proposal.bc',work/'obligations.json','segregated'])
   task.command(raw,'emit-proposal',['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',work/'proposal.bc','-o',work/'v1.o'])
   body=(work/'v1.o').read_bytes();write_serial_artifact(process.stdin,body,binary=True)
   task.packed(raw/'delivery.json.gz',json.dumps(dict(encoding='binary',bytes=len(body),host_begin_ns=begin,host_end_ns=time.monotonic_ns(),profile_pid=profile['pid'],scope='Host phase nested in guest wait; not added to guest clock')).encode())
   with tarfile.open(raw/'derived-inputs.tar.gz','w:gz')as t:
    for file in sorted(work.iterdir()):t.add(file,arcname=file.name)
 return receive

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--finish-preparation',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--arm',choices=ARMS);a=p.parse_args()
 if a.prepare:prepare();return
 if a.finish_preparation:
  if not a.state:p.error('--state required')
  s=json.loads(a.state.read_text());finish_preparation(Path(s['build']),Path(s['raw']));return
 if not a.state or not a.arm:p.error('--state and --arm required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);
 size='full'if a.arm.startswith('full-')else'short';order='forward'if a.arm in ['observed','shift-control']else a.arm.rsplit('-',1)[1];mode='observed'if a.arm=='observed'else'shift'if a.arm=='shift-control'else'aligned';files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','munmap.o','munmap-fields.tsv','observer.o','versions.json']};task.guest(w/'guest',r,task.IMAGE,files,f'/controller {size} {order} {mode} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.arm,memory_mib=2048,timeout_seconds=240,on_serial=arrival(w,r,a.arm),extra_qemu_args=['-monitor','none','-serial','stdio'])
 rc=int(gzip.decompress((r/a.arm/'controller.rc.gz').read_bytes()));print(a.arm,'controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
