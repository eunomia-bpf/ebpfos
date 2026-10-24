#!/usr/bin/env python3
"""Snapshot completed conditional CRC episodes for measured cost attribution."""
import argparse,csv,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
COHORTS={'retained-uniform':'wk-git-crc-conditional-reuse-20261021-01','fresh-uniform':'wk-git-crc-fresh-reuse-20261021-01','fresh-delta-transfer':'wk-git-crc-fresh-delta-20261021-02','fresh-delta-matched':'wk-git-crc-matched-delta-20261021-01','retained-mixed':'wk-git-crc-mixed-reuse-20261021-02'}
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--runs-root',type=Path);p.add_argument('--report-dir',type=Path)
 for cohort in COHORTS:p.add_argument('--'+cohort+'-run',type=Path)
 a=p.parse_args();out=a.out.resolve();out.mkdir();sources=[]
 for cohort,folder in COHORTS.items():
  override=getattr(a,cohort.replace('-','_')+'_run');source=override.resolve()if override else(a.runs_root.resolve()/folder if a.runs_root else ROOT/'results'/folder);child=source if cohort=='retained-mixed'else source/'resident';case='mixed'if cohort=='retained-mixed'else'uniform';dest=out/cohort;dest.mkdir();state=record(source/'state.json.gz')
  if not state['complete']:raise ValueError(cohort+' is incomplete')
  history=record(child/'plan.json.gz')['historical_charge_ns'];sources.append(dict(cohort=cohort,source_run=str(source),history_charge_ns=history,case=case))
  for name in ['state.json.gz','report.csv.gz']:(dest/name).write_bytes((source/name).read_bytes())
  for copy in [1,2]:
   episode=dest/('copy-'+str(copy));episode.mkdir()
   for name in ['decision.csv.gz','costs.json.gz']:(episode/name).write_bytes((child/(case+'-'+str(copy))/name).read_bytes())
   keep=int(table(episode/'decision.csv.gz')[0]['keep_reuse'])
   for stage in ['calibration']+(['future']if keep else[]):
    guest=episode/stage;guest.mkdir()
    for name in ['jobs.csv.gz','checks.csv.gz','clock.csv.gz','control.rc.gz']:(guest/name).write_bytes((child/(case+'-'+stage+'-'+str(copy))/name).read_bytes())
 plan=dict(sources=sources,selected_before_derivation_ns=time.time_ns(),horizon=8192,prefixes=[1024,2048,4096,8192],scope='completed trace attribution only; cohorts and copies separate; all observed qualification and rollout overhead charged upfront for prefix balances; earlier harness/reporting/billing excluded; counterfactual/native audit job costs and historical authoring separate; overhead budget is arithmetic on observed savings, not a forecast or executed optimization',new_KVM_boots=0,new_agent_credit_ns=0)
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 command=[sys.executable,HERE/'report.py',out]
 if a.report_dir:command+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(command,cwd=ROOT,check=True)
if __name__=='__main__':main()
