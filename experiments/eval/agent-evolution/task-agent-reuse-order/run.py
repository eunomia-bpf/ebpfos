#!/usr/bin/env python3
"""Forward/reverse copy consumption with the same binary and complete episode clocks."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile
ROOT=Path(__file__).resolve().parents[4];BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def prepare():
 name='wk-task-agent-reuse-order-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-reuse-order-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 for file in ['experiments/eval/agent-evolution/task-agent/controller.cpp','experiments/eval/agent-evolution/task-agent-reuse/controller.cpp','experiments/eval/agent-evolution/agent_payback.h']:
  p=w/'source'/file;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/file,p)
 src=w/'source/experiments/eval/agent-evolution/task-agent-reuse/controller.cpp';build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv)
 # Reconstruct exactly the same frozen calibration from the committed prior CSV.
 calibration_spec=importlib.util.spec_from_file_location('reuse_run',ROOT/'experiments/eval/agent-evolution/task-agent-reuse/run.py');calibration=importlib.util.module_from_spec(calibration_spec);calibration_spec.loader.exec_module(calibration);calibration.write_calibration(w,r)
 (r/'plan.json.gz').write_bytes(gzip.compress(json.dumps(dict(boots=2,orders=[[0,1,2],[2,1,0]],same_binary=True,short_units=65536,long_units=1048576,local_units=4096,load_order=[0,1,2],native_brackets='before and after every complete episode',prior_calibration_creation='excluded sunk cost',cold_loading='first consumed copy',retirement='last consumed copy',canonical_copies=0,cpus=4,memory_mib=2048)).encode()))
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer','calibration.txt']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--reverse',action='store_true');a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state:p.error('--state required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);arm='reverse'if a.reverse else'forward';files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o','calibration.txt']};task.guest(w/'guest',r,task.IMAGE,files,f'/controller {arm} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',arm,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/arm/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
