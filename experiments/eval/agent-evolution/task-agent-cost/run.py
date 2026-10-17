#!/usr/bin/env python3
"""Measure a qualification-cost-aware decision using the existing admitted bodies."""
from pathlib import Path
import argparse,datetime,gzip,importlib.util,json,shutil,tarfile
ROOT=Path(__file__).resolve().parents[4];BASE=ROOT/'results/wk-task-agent-holdout-20261017T102558Z'
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def prepare():
 name='wk-task-agent-payback-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-payback-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 for file in ['experiments/eval/agent-evolution/task-agent/controller.cpp','experiments/eval/agent-evolution/agent_payback.h']:shutil.copyfile(ROOT/file,w/'source'/file)
 build=json.loads(gzip.decompress((BASE/'controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-holdout-20261017T102558Z');argv=[x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv)
 plan=dict(question='Does the actual agent reject a steady-rate gain that cannot repay measured qualification within the remaining work?',remaining_units=65536,holdout_units=32768,copies=3,boots=1,cold_setup='measured boot setup/loading/view construction charged once to first copy',qualification='wall from first copy training through decision; includes actual unselected controls and reporting',preexisting_objects=True,new_source_compilation=False,clock='CLOCK_MONOTONIC',cpus=4,memory_mib=2048,canonical_copies=0,new_whole_image_credit=0)
 (r/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state:p.error('--state required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o']}
 task.guest(w/'guest',r,task.IMAGE,files,'/controller payback-forward > /output/controller.log 2>&1\necho $? > /output/controller.rc\n','forward',memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/'forward/controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
