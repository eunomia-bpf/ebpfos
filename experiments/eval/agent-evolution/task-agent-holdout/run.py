#!/usr/bin/env python3
"""Replay the admitted hint proposal with a same-task post-training holdout."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile
ROOT=Path(__file__).resolve().parents[4]
BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def prepare():
 name='wk-task-agent-holdout-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-holdout-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 header=w/'source/experiments/eval/agent-evolution/agent_payback.h';header.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'experiments/eval/agent-evolution/agent_payback.h',header);src=w/'source/experiments/eval/agent-evolution/task-agent/controller.cpp';shutil.copyfile(ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',src)
 build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv)
 packed(r/'plan.json.gz',dict(question='Do favorable training decisions survive original/proposal/original holdouts on the same held task?',base_result='435167490',reused_original_and_proposal_objects=True,new_component_compilation=False,holdout_rounds=3,holdout_units=32768,final_units=65536,rule='pilot must pass; every holdout proposal must beat both original windows by 5 percent and use fewer mmap calls',copies=3,boots=2,clock='CLOCK_MONOTONIC',cpus=4,memory_mib=2048,canonical_copies=0,new_whole_image_credit=0))
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);p.add_argument('--label');p.add_argument('--reverse',action='store_true');a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state or not a.label:p.error('--state and --label required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o']}
 mode='holdout-reverse'if a.reverse else'holdout-forward';task.guest(w/'guest',r,task.IMAGE,files,f'/controller {mode} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n',a.label,memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/a.label/'controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
