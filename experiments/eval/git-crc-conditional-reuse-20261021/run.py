#!/usr/bin/env python3
"""Exercise conditional retained rollout using existing compiled CRC and held-out inputs."""
import argparse,csv,gzip,json,subprocess,sys,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--future-fixtures',type=Path,default=ROOT/'results/wk-git-crc-heldout-20261021-01/fixtures');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();history=0
 for copy in [1,2]:
  with gzip.open(a.source_run/f'compiled-{copy}/decision.csv.gz','rt')as stream:history=max(history,int(next(csv.DictReader(stream))['fee_ns']))
 scope='existing compiled four-byte CRC versus original Linux source and unchanged control; preselected prior held-out uniform pack; conditional runner positive-path verification; no new proposal or compiler run; preparation,qualification,selection and conditional rollout charged; pre-episode research/planning and later reporting/billing excluded; historical authoring stays separate; bounded reuse net is not full agent net'
 plan=dict(existing_proposal=True,selected_before_run_ns=time.time_ns(),source_run=str(a.source_run.resolve()),fixtures=str(a.fixtures.resolve()),future_fixtures=str(a.future_fixtures.resolve()),future_jobs=8192,history_charge_ns=history,scope=scope);packed(out/'proposal-plan.json.gz',plan);state=dict(complete=False,KVM_boots=0,phase='conditional reuse');packed(out/'state.json.gz',state)
 packed(out/'current-prefix.json.gz',dict(ns=0,scope='episode starts at invocation; no new source authoring; runtime preparation is charged by the runner; pre-episode research/planning and later reporting excluded'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 try:
  result=subprocess.run(list(map(str,[sys.executable,HERE.parent/'git-crc-four-steps-20261021/qualify.py','--out',out/'resident','--source-run',a.source_run.resolve(),'--fixtures',a.fixtures.resolve(),'--future-fixtures',a.future_fixtures.resolve(),'--work-root',a.work_root.resolve(),'--history-charge-ns',history,'--scope',scope])),cwd=ROOT)
  child=json.loads(gzip.decompress((out/'resident/state.json.gz').read_bytes()));state.update(complete=child['complete']and result.returncode==0,KVM_boots=child['KVM_boots'],phase=child['phase'],returncode=result.returncode)
  if child.get('error'):state['error']=child['error']
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  packed(out/'state.json.gz',state);argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
