#!/usr/bin/env python3
"""Matched identical-input native/original/proposal syscall costs and native shams."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def prepare(state=None):
 if state:
  s=json.loads(state.read_text());w=Path(s['build']);r=Path(s['raw'])
 else:
  name='wk-task-entry-identical-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-entry-identical-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 for file in [HERE/'controller.cpp',ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',ROOT/'experiments/eval/native_mmap_call.h',ROOT/'experiments/eval/agent-evolution/agent_payback.h']:
  p=w/'source'/file.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,p)
 previous=r/'controller-build.json.gz'
 if previous.exists()and json.loads(gzip.decompress(previous.read_bytes()))['rc']:
  previous.rename(r/'initial-controller-build.json.gz')
 src=w/'source'/HERE.relative_to(ROOT)/'controller.cpp';build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv)
 task.packed(r/'plan.json.gz',json.dumps(dict(boots=4,arms=['active-forward','sham-forward','sham-reverse','active-reverse'],copies=3,forms='native before; original/proposal counterbalanced; native after',lengths=[12288,28672,2093056],trials_per_cell=31,same_arguments_and_effects=True,timer='mmap syscall only; munmap and all checks outside',sham='six real graphs resident; every task selection native',compiler_credit=0,canonical_copies=0,cpus=4,memory_mib=2048)).encode())
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--arm',choices=['active-forward','sham-forward','sham-reverse','active-reverse']);a=p.parse_args()
 if a.prepare:prepare(a.state);return
 if not a.state or not a.arm:p.error('--state and --arm required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);kind,order=a.arm.split('-');files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o']};task.guest(w/'guest',r,task.IMAGE,files,f'/controller {order} {kind} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.arm,memory_mib=2048,timeout_seconds=240)
 rc=int(gzip.decompress((r/a.arm/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
