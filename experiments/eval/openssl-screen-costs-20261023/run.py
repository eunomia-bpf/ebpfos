#!/usr/bin/env python3
"""Explain charged screen-policy costs from completed KVM clocks and child counters."""
import argparse,gzip,json,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-budget-screen-20261023-01');p.add_argument('--report-dir',type=Path,default=HERE);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));a=p.parse_args();source=a.source_run.absolute();assert json.loads(gzip.decompress((source/'state.json.gz').read_bytes()))['complete']
 a.raw_root.mkdir(parents=True,exist_ok=True);raw=a.out.absolute();raw.parent.mkdir(parents=True,exist_ok=True);raw.symlink_to(Path(tempfile.mkdtemp(prefix=raw.name+'-',dir=a.raw_root)),target_is_directory=True);inputs=raw/'inputs';inputs.mkdir();names=['plan.json.gz','state.json.gz','preparation.json.gz','supervisor-exit.json.gz','report.csv.gz','independent-controls.json.gz']
 for copy in[1,2]:
  for mode in['full','screen']:
   label=f'copy-{copy}-{mode}';names +=[f'{label}/{n}.csv.gz'for n in['batches','jobs','decision-cost','outcome']]+[label+'-elapsed.json.gz',label+'-command.json.gz']
 for name in names:
  target=inputs/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((source/name).read_bytes())
 plan=dict(source_run=str(source),snapshots=names,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,scope='exact observed wall-cost identity;qualification includes startup/boundaries/calibration but excludes final selector;batch wall excludes output checks;guest remainder includes checking,final decision,publication,boot,transport,teardown;not isolated startup or compiler overhead;paired production blocks are from sequential guests')
 (raw/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in['run.py','report.py','audit.py']:(raw/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 for name,extra in[('report.py',['--report-dir',a.report_dir]),('audit.py',['--report',a.report_dir/'results.csv'])]:
  q=subprocess.run(list(map(str,[sys.executable,HERE/name,raw,*extra])),cwd=ROOT,capture_output=True);(raw/(name+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode()
 (raw/'state.json.gz').write_bytes(gzip.compress(json.dumps(dict(complete=True,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)).encode()))
if __name__=='__main__':main()
