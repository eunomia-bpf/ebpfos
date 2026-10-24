#!/usr/bin/env python3
"""Reconstruct trial wall accounting from retained CRC evaluation intervals."""
import argparse,csv,gzip,json,shutil,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--ledger-run',type=Path,default=ROOT/'results/wk-git-crc-episode-ledger-20261022-02');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);ledger=a.ledger_run.absolute();plan=record(ledger/'plan.json.gz');snapshots=[]
 def snapshot(origin,saved):
  saved.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(origin,saved);snapshots.append(dict(source=str(origin),saved=str(saved.relative_to(out))))
 for name in ['plan.json.gz','report.csv.gz']:snapshot(ledger/name,out/('ledger-'+name))
 for source in plan['sources']:
  name=source['cohort'];child=Path(source['source_run'])/source['child'];dest=out/name
  for name_in,name_out in [('clock.json.gz','clock.json.gz'),('preparation.json.gz','preparation.json.gz'),('plan.json.gz','source-plan.json.gz'),('run.py.gz','source-run.py.gz')]:snapshot(child/name_in,dest/name_out)
  for copy in [1,2]:
   ep=ledger/name/f'copy-{copy}';target=dest/f'copy-{copy}'
   for filename in ['decision.csv.gz','costs.json.gz']:snapshot(ep/filename,target/filename)
   if(ep/'future.csv.gz').exists():snapshot(ep/'future.csv.gz',target/'future.csv.gz')
 fact=dict(ledger_run=str(ledger),sources=plan['sources'],snapshots=snapshots,selected_before_derivation_ns=time.time_ns(),new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,scope='retrospective trial wall balances;charge shared preparation once;remove measured future diagnostic intervals only for sequential copies;parallel elapsed intervals cannot be added;no full agent net or deployment-without-audits execution claim')
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(fact).encode()))
 for name in ['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
