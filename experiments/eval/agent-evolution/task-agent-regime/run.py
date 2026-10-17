#!/usr/bin/env python3
"""Measure fresh keep decisions and post-deployment workload-change feedback."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def prepare():
 name='wk-task-agent-regime-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-regime-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 for file in [HERE/'controller.cpp',ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',ROOT/'experiments/eval/native_mmap_call.h',ROOT/'experiments/eval/agent-evolution/agent_payback.h']:
  p=w/'source'/file.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,p)
 src=w/'source'/HERE.relative_to(ROOT)/'controller.cpp';build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv)
 task.packed(r/'plan.json.gz',json.dumps(dict(boots=2,orders=[[0,1,2],[2,1,0]],copies=3,legacy_remaining_units=1048576,aligned_remaining_units=65536,trial_units=4096,trial_rounds=3,objective='every trial >5 percent faster than both original neighbors, fewer actual mmap calls, projected remaining saving repays actual qualification',cold_charge='all six graphs charged once to first initial decision',input_change='legacy raw hints become prealigned while chosen view remains selected',policy='retained original/proposal objects; no new source composition or image credit',prior_calibration='none',canonical_copies=0,cpus=4,memory_mib=2048)).encode())
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--reverse',action='store_true');a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state:p.error('--state required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);arm='reverse'if a.reverse else'forward';files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o']};task.guest(w/'guest',r,task.IMAGE,files,f'/controller {arm} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',arm,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/arm/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
