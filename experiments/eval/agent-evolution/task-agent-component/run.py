#!/usr/bin/env python3
"""Measure agent episodes for a verified mmap+munmap task component."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile,subprocess,re,zipfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
ARMS=['forward','reverse','observed']
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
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
 name='wk-task-agent-component-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-component-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 source=HERE/'controller.cpp'
 for file in [source,ROOT/'experiments/eval/agent-evolution/task-agent-shared-mm/shared_control.h',ROOT/'experiments/rt-live/task_components.h',ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',ROOT/'experiments/eval/native_mmap_call.h',ROOT/'experiments/eval/agent-evolution/agent_payback.h']:
  p=w/'source'/file.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,p)
 with zipfile.ZipFile(ROOT/'results/rt-mm-component-20261017-01/inputs.zip')as z:
  for member,target in [('build/multi/v1-f1.o','munmap.o'),('canonical/__x64_sys_munmap/fields.tsv','munmap-fields.tsv'),('build/multi/observer.o','observer.o')]:
   (w/target).write_bytes(z.read(member))
 versions=[[dict(function='__x64_sys_mmap',object='/v'+str(version%2)+'.o',fields='/fields.tsv'),dict(function='__x64_sys_munmap',object='/munmap.o',fields='/munmap-fields.tsv')]for version in range(6)]
 (w/'versions.json').write_text(json.dumps(versions))
 finish_preparation(w,r)
def finish_preparation(w,r):
 src=w/'source'/(HERE/'controller.cpp').relative_to(ROOT);build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv);raw_control_readback(w,r)
 task.packed(r/'plan.json.gz',json.dumps(dict(boots=3,arms=ARMS,primary_timing_boots=2,diagnostic_observed_boots=1,exports_per_view=2,views=6,real_graphs_per_boot=12,copies=3,orders=[[0,1,2],[2,1,0]],native_episode_units=[1048576,65536,65536,64],native_episode_modes=['L','N','N','L'],shared_mm=True,clone_flags='CLONE_VM|SIGCHLD',separate_process_groups=True,control='raw syscalls only; held native control; 64 units per window; no concurrent mmap work',qualification='three strict passing 4096-unit trials and measured cost gate; stop only after a failed conjunct',charge='cold graph loading once to first copy; all episode qualification/work/monitor/restore; final graph retirement once to last copy',excluded='host composition, KVM startup, common backing/fork setup, native-oracle measurement windows',canonical_copies=0,cpus=4,memory_mib=2048)).encode())
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer','munmap.o','munmap-fields.tsv','observer.o','versions.json']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(ROOT/'.build/wk-whole-kernel/task-agent-component-current.json',flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--finish-preparation',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--arm',choices=ARMS);a=p.parse_args()
 if a.prepare:prepare();return
 if a.finish_preparation:
  if not a.state:p.error('--state required')
  s=json.loads(a.state.read_text());finish_preparation(Path(s['build']),Path(s['raw']));return
 if not a.state or not a.arm:p.error('--state and --arm required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);order=a.arm;flag='';files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o','munmap.o','munmap-fields.tsv','observer.o','versions.json']};task.guest(w/'guest',r,task.IMAGE,files,f'/controller {order}{flag} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.arm,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.arm/'controller.rc.gz').read_bytes()));print(a.arm,'controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
