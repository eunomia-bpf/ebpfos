#!/usr/bin/env python3
"""Measure cadence and backing-file controls for task-view switching."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
ARMS=['paced-shared-forward','unpaced-shared-forward','unpaced-separate-forward','paced-separate-forward','paced-separate-reverse','unpaced-separate-reverse','unpaced-shared-reverse','paced-shared-reverse']
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def prepare():
 name='wk-task-switch-matrix-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-switch-matrix-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 source=ROOT/'experiments/eval/agent-evolution/task-switch-continuity/controller.cpp'
 for file in [source,ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',ROOT/'experiments/eval/native_mmap_call.h',ROOT/'experiments/eval/agent-evolution/agent_payback.h']:
  p=w/'source'/file.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,p)
 src=w/'source'/source.relative_to(ROOT);build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv)
 task.packed(r/'plan.json.gz',json.dumps(dict(boots=8,arms=ARMS,copies=3,rounds=2,controller_cpu=0,worker_cpu=1,requested_period_ns={'paced':20000,'unpaced':0},backing_modes=['shared-file-disjoint-pages','separate-files'],baseline_us=200000,worker='page7; selected task writes page0 and maps pages0..6',fork='worker starts before any manager or compiled view',retained_parent_units_per_boot=3072,retained_selections_per_boot=24,new_whole_image_credit=0,canonical_copies=0,cpus=4,memory_mib=2048)).encode())
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--arm',choices=ARMS);a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state or not a.arm:p.error('--state and --arm required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);pacing,sharing,order=a.arm.split('-');flag=f' {sharing} {pacing}';files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o']};task.guest(w/'guest',r,task.IMAGE,files,f'/controller {order}{flag} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.arm,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.arm/'controller.rc.gz').read_bytes()));print(a.arm,'controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
