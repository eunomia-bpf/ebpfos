#!/usr/bin/env python3
"""Summarize high-call CPU prices and one-call resolution on the same28 fixtures."""
import argparse,gzip,json,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--scale-run',type=Path,default=ROOT/'results/wk-witnessed-cpu-scale-20261022-02');p.add_argument('--readonly-run',type=Path,default=ROOT/'results/wk-witnessed-readonly-20261022-01');p.add_argument('--low-run',type=Path,default=ROOT/'results/wk-witnessed-single-call-20261022-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);started=time.monotonic_ns();snap=out/'snapshots';snap.mkdir();functions=record(a.scale_run/'plan.json.gz')['functions'];assert len(functions)==27;functions=dict(functions,dentry='d_op_flags');assert functions==record(a.low_run/'plan.json.gz')['functions'];sources=dict(scale=str(a.scale_run.absolute()),readonly=str(a.readonly_run.absolute()),low=str(a.low_run.absolute()));plan=dict(sources=sources,functions=functions,source_KVM_guests=6,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,scope='28 existing bounded recipes;high CPU interval1024 to16384 with16 request replays;low zero/one with1024 request replays;different guests/loaded instances,not paired across studies;no high-minus-low subtraction,isolated body price or new coverage');packed(out/'plan.json.gz',plan)
 def copy(source,target):
  dest=snap/target;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(source.read_bytes())
 for source,label in [(a.scale_run,'scale'),(a.readonly_run/'cpu-scale','readonly'),(a.low_run,'low')]:
  assert record(source/'state.json.gz')['complete'];copy(source/'plan.json.gz',label+'-plan.json.gz')
 for label in functions:
  high=a.scale_run if label!='dentry'else a.readonly_run/'cpu-scale'
  for copy_id in [1,2]:
   name=f'copy-{copy_id}/{label}-cases.csv.gz';copy(high/name,'high/'+name);copy(a.low_run/name,'low/'+name)
 names={name for label in functions if label!='dentry'for name in [label+'.o',label+'/native.o',label+'/native-source.o',label+'/paired-control.cpp']};high=retained_work_members(a.scale_run,names);high.update(retained_work_members(a.readonly_run/'cpu-scale',{'dentry.o','dentry/native.o','dentry/native-source.o','dentry/paired-control.cpp'}));low=retained_work_members(a.low_run,set(high));assert len(high)==112 and high==low
 for name,data in high.items():q=snap/'inputs'/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(gzip.compress(data))
 for name,source in [('high-prices.csv.gz',ROOT/'archive/experiments/eval/witnessed-cpu-contrasts-20261022/results.csv'),('readonly-prices.csv.gz',ROOT/'archive/experiments/eval/witnessed-readonly-20261022/results.csv'),('low-prices.csv.gz',ROOT/'archive/experiments/eval/witnessed-single-call-20261022/results.csv')]:
  (snap/name).write_bytes(gzip.compress(source.read_bytes()))
 for name in ['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 packed(out/'input-controls.json.gz',dict(input_artifacts_byte_equal=112,snapshot_files=sum(p.is_file()for p in snap.rglob('*')),canonical_artifacts_copied=0,new_KVM_boots=0));packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',dict(complete=True,new_KVM_boots=0))
 with tarfile.open(out/'work.tar.gz.partial','w:gz')as t:t.add(snap,arcname='snapshots')
 (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
