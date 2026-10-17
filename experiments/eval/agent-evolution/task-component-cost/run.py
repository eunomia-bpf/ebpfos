#!/usr/bin/env python3
"""Measure matched ordinary mmap/munmap costs through two-export task components."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile,subprocess,re,zipfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
ARMS=['active-forward','sham-forward','sham-reverse','active-reverse','observed-forward']
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def prepare():
 name='wk-task-component-cost-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-component-cost-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 source=HERE/'controller.cpp'
 for file in [source,ROOT/'experiments/rt-live/task_components.h',ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',ROOT/'experiments/eval/native_mmap_call.h',ROOT/'experiments/eval/agent-evolution/agent_payback.h']:
  p=w/'source'/file.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,p)
 with zipfile.ZipFile(ROOT/'results/rt-mm-component-20261017-01/inputs.zip')as z:
  for member,target in [('build/multi/v1-f1.o','munmap.o'),('canonical/__x64_sys_munmap/fields.tsv','munmap-fields.tsv'),('build/multi/observer.o','observer.o')]:
   (w/target).write_bytes(z.read(member))
 versions=[[dict(function='__x64_sys_mmap',object='/v'+str(version%2)+'.o',fields='/fields.tsv'),dict(function='__x64_sys_munmap',object='/munmap.o',fields='/munmap-fields.tsv')]for version in range(6)]
 (w/'versions.json').write_text(json.dumps(versions))
 finish_preparation(w,r)
def finish_preparation(w,r):
 src=w/'source'/(HERE/'controller.cpp').relative_to(ROOT);build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv);task.command(r,'host-controller-toolchain',['clang++-18','--version'])
 task.packed(r/'plan.json.gz',json.dumps(dict(boots=5,arms=ARMS,primary_timing_boots=4,observed_boots=1,exports_per_view=2,views=6,real_graphs_per_boot=12,copies=3,lengths=[12288,28672,2093056],trials_per_cell=31,observed_trials_per_cell=1,forms='native before; original/proposal counterbalanced; native after',timers=['ordinary mmap syscall','ordinary munmap syscall'],sham='all twelve real graphs resident; every actual selection native',inputs='same prealigned address,length,flags,protection,fd,offset and VMA counts; same first/last page touches',canonical_copies=0,cpus=4,memory_mib=2048)).encode())
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer','munmap.o','munmap-fields.tsv','observer.o','versions.json']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(ROOT/'.build/wk-whole-kernel/task-component-cost-current.json',flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--finish-preparation',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--arm',choices=ARMS);a=p.parse_args()
 if a.prepare:prepare();return
 if a.finish_preparation:
  if not a.state:p.error('--state required')
  s=json.loads(a.state.read_text());finish_preparation(Path(s['build']),Path(s['raw']));return
 if not a.state or not a.arm:p.error('--state and --arm required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);kind,order=a.arm.split('-');files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o','munmap.o','munmap-fields.tsv','observer.o','versions.json']};task.guest(w/'guest',r,task.IMAGE,files,f'/controller {order} {kind} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.arm,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.arm/'controller.rc.gz').read_bytes()));print(a.arm,'controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
