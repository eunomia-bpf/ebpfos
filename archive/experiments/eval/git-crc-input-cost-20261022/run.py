#!/usr/bin/env python3
"""Recover input-specific matched CRC costs from four retained KVM guests."""
import argparse,gzip,json,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--mixed-run',type=Path,default=ROOT/'results/wk-git-crc-matched-cpu-20261022-01');p.add_argument('--large-run',type=Path,default=ROOT/'results/wk-git-crc-large-matched-20261022-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);snap=out/'snapshots';snap.mkdir();started=time.monotonic_ns();sources=dict(mixed=str(a.mixed_run.absolute()),large=str(a.large_run.absolute()));packed(out/'plan.json.gz',dict(sources=sources,workers=[8,16],copies=2,source_KVM_guests=4,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,scope='input-specific whole Git/descendant CPU by paired job;identical compiled/native CRC candidate and public adapter;input job counts are actual observations,not independent statistical trials;different studies and pack sizes are not controlled causal size contrasts;no per-pack makespan allocation or isolated function cost'))
 names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','native-source.o','wkcrc.so','candidate-native.o','test-native','candidate.cpp','provider.cpp','test_native.cpp'};reference=None
 for study,path,prefix in [('mixed',a.mixed_run,'mixed'),('large',a.large_run,'uniform')]:
  assert record(path/'state.json.gz')['complete'];target=snap/study;target.mkdir()
  relative=['plan.json.gz','state.json.gz','pack-fixtures.json.gz','independent-controls.json.gz']
  for copy in [1,2]:relative += [f'{prefix}-{copy}/{n}.gz'for n in ['jobs.csv','batches.csv','control.rc','cpu-counter.csv']]
  for name in relative:
   dest=target/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((path/name).read_bytes())
  artifacts=retained_work_members(path,names)
  if reference is None:reference=artifacts
  else:assert artifacts==reference,'compiled/native inputs differ between studies'
  for name,data in artifacts.items():dest=target/'inputs'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(gzip.compress(data))
 for name in ['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 with tarfile.open(out/'work.tar.gz.partial','w:gz')as t:t.add(snap,arcname='snapshots')
 (out/'work.tar.gz.partial').replace(out/'work.tar.gz');packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',dict(complete=True,new_KVM_boots=0))
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
