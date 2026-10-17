#!/usr/bin/env python3
"""Reuse measured calibration, then locally recheck any proposed long-task keep."""
from pathlib import Path
import argparse,csv,datetime,gzip,importlib.util,json,shutil,tarfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;BASE=ROOT/'results/wk-task-agent-20261017T100419Z'
spec=importlib.util.spec_from_file_location('task_run',ROOT/'experiments/eval/agent-evolution/task-agent/run.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
def write_calibration(w,r):
 rows=list(csv.DictReader((ROOT/'experiments/eval/agent-evolution/task-agent-payback/cost-decisions.csv').open()));passing=[x for x in rows if x['objective']=='unchanged-legacy-client'and x['timing_keep']=='1'];assert len(passing)==2
 saving=min(int(x['minimum_saving_per32768_ns'])for x in passing);refresh=max(int(x['qualification_ns'])for x in passing)//24;cold=max(int(x['cold_setup_ns'])for x in rows)
 (w/'calibration.txt').write_text(f'{saving} 32768 {refresh} {cold}\n');(r/'calibration.json.gz').write_bytes(gzip.compress(json.dumps(dict(source_commit='eae35c6aa',source='experiments/eval/agent-evolution/task-agent-payback/cost-decisions.csv',positive_timing_copies=2,total_copies=3,saving_ns=saving,units=32768,estimated_refresh_ns=refresh,estimated_cold_ns=cold,refresh_projection='one 4096-unit bracket instead of three 32768-unit brackets: divide prior qualification by24; estimate only',failed_copy_excluded=True)).encode()))
def prepare():
 name='wk-task-agent-reuse-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build/wk-whole-kernel'/name;r=ROOT/'results'/name;w.mkdir();r.mkdir();state=ROOT/'.build/wk-whole-kernel/task-agent-reuse-current.json';state.write_text(json.dumps(dict(build=str(w),raw=str(r))))
 for name in ['prepared-inputs.tar.gz','controller-source.tar.gz']:
  with tarfile.open(BASE/name)as t:t.extractall(w,filter='data')
 src=w/'source'/HERE.relative_to(ROOT)/'controller.cpp';src.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE/'controller.cpp',src);shutil.copyfile(ROOT/'experiments/eval/agent-evolution/task-agent/controller.cpp',w/'source/experiments/eval/agent-evolution/task-agent/controller.cpp');shutil.copyfile(ROOT/'experiments/eval/agent-evolution/agent_payback.h',w/'source/experiments/eval/agent-evolution/agent_payback.h')
 build=json.loads(gzip.decompress((BASE/'fixed-controller-build.json.gz').read_bytes()));old=str(ROOT/'.build/wk-whole-kernel/wk-task-agent-20261017T100419Z');argv=[str(src)if x.endswith('/task-agent/controller.cpp')else x.replace(old,str(w))for x in build['argv']];task.command(r,'controller-build',argv)
 write_calibration(w,r)
 plan=dict(short_units=65536,long_units=1048576,local_units=4096,copies=3,boots=1,order='native-before/agent-episode/native-after; fixed order retained',cold='cohort load inside first long episode',teardown='all graphs closed inside last long episode',prior_calibration_creation='previous sunk study cost excluded; not full agent-lifetime profit',canonical_copies=0,cpus=4,memory_mib=2048)
 (r/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 with tarfile.open(r/'prepared-inputs.tar.gz','w:gz')as t:
  for name in ['controller','policy.c','policy-native.o','task-manager.o','fields.tsv','v0.o','v1.o','policy.bc','proposal.bc','obligations.json','composer','calibration.txt']:t.add(w/name,arcname=name)
 task.source_archive(w,r);print(state,flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--state',type=Path);a=p.parse_args()
 if a.prepare:prepare();return
 if not a.state:p.error('--state required')
 s=json.loads(a.state.read_text());w=Path(s['build']);r=Path(s['raw']);files={n:w/n for n in ['controller','task-manager.o','fields.tsv','v0.o','v1.o','calibration.txt']};task.guest(w/'guest',r,task.IMAGE,files,'/controller > /output/controller.log 2>&1\necho $? > /output/controller.rc\n','reuse',memory_mib=2048,timeout_seconds=300)
 rc=int(gzip.decompress((r/'reuse/controller.rc.gz').read_bytes()));print('controller rc',rc,flush=True)
 if rc:raise SystemExit(rc)
if __name__=='__main__':main()
