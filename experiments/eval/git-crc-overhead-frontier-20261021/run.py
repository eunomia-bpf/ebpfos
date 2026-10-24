#!/usr/bin/env python3
"""Compare concurrent Git means and tails using existing balanced KVM cohorts."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--concurrent-run',type=Path,default=ROOT/'results/wk-git-crc-concurrent-20261021-02');p.add_argument('--delta-run',type=Path,default=ROOT/'results/wk-git-crc-delta-concurrent-20261021-01');p.add_argument('--mixed-run',type=Path,default=ROOT/'results/wk-git-crc-mixed-concurrent-20261021-01');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();groups=dict(concurrent=a.concurrent_run.resolve(),delta=a.delta_run.resolve(),mixed=a.mixed_run.resolve());catalog=[]
 for group,source in groups.items():
  target=out/group;target.mkdir()
  for name in ['plan.json.gz','state.json.gz','report.csv.gz']:(target/name).write_bytes((source/name).read_bytes())
  cases=['uniform','source']if group=='concurrent'else['calibration','future']if group=='delta'else['mixed']
  for case in cases:
   label=case if group=='concurrent'else'delta-'+case if group=='delta'else'mixed';catalog.append(dict(workload=label,group=group,source_run=str(source),source_case=case))
   for copy in [1,2]:
    guest=out/label/('copy-'+str(copy));guest.mkdir(parents=True,exist_ok=True)
    for name in ['batches.csv.gz','jobs.csv.gz','clock.csv.gz','control.rc.gz']:(guest/name).write_bytes((source/(case+'-'+str(copy))/name).read_bytes())
 packed(out/'plan.json.gz',dict(selected_before_derivation_ns=time.time_ns(),catalog=catalog,groups={k:str(v)for k,v in groups.items()},workers=[1,2,4],arms=['original','selected'],natives=['native-source','native-zlib'],threshold_percent=[10,25,50],scope='five workload populations kept separate; two existing guests each; raw batch quantiles96 samples,block quantiles24 means of four replays; no pooled timings,new execution,agent decision or savings credit',new_KVM_boots=0,new_agent_credit_ns=0))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 command=[sys.executable,HERE/'report.py',out]
 if a.report_dir:command+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(command,cwd=ROOT,check=True)
if __name__=='__main__':main()
