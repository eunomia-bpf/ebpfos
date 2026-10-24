#!/usr/bin/env python3
"""Snapshot completed reuse episodes for a cost-prediction audit, without guests."""
import argparse,csv,gzip,json,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
# name, retained run, child directory, case, jobs per timed window
COHORTS=[
 ('retained-uniform','wk-git-crc-conditional-reuse-20261021-01','resident','uniform',1),
 ('fresh-uniform','wk-git-crc-fresh-reuse-20261021-01','resident','uniform',1),
 ('fresh-delta-transfer','wk-git-crc-fresh-delta-20261021-02','resident','uniform',1),
 ('fresh-delta-matched','wk-git-crc-matched-delta-20261021-01','resident','uniform',1),
 ('retained-mixed','wk-git-crc-mixed-reuse-20261021-02','','mixed',1),
 ('eight-mixed','wk-git-crc-eight-reuse-20261021-01','','mixed',8),
 ('eight-large','wk-git-crc-large-eight-20261022-01','resident','uniform-large',8),
]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE)
 for name,*_ in COHORTS:p.add_argument('--'+name+'-run',type=Path)
 a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve()));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(backing,target_is_directory=True);sources=[]
 for name,folder,subdir,case,width in COHORTS:
  override=getattr(a,name.replace('-','_')+'_run');source=override.absolute()if override else ROOT/'results'/folder;child=source/subdir;state=record(source/'state.json.gz')
  if not state['complete']:raise ValueError(name+' is incomplete')
  dest=out/name;dest.mkdir();sources.append(dict(cohort=name,source_run=str(source),child=subdir,case=case,jobs_per_timed_window=width))
  for name_in,name_out in [(source/'state.json.gz','state.json.gz'),(source/'report.csv.gz','report.csv.gz'),(child/'plan.json.gz','source-plan.json.gz')]:(dest/name_out).write_bytes(name_in.read_bytes())
  for copy in [1,2]:
   episode=dest/f'copy-{copy}';episode.mkdir()
   for filename in ['decision.csv.gz','costs.json.gz']:(episode/filename).write_bytes((child/f'{case}-{copy}'/filename).read_bytes())
   with gzip.open(episode/'decision.csv.gz','rt')as stream:keep=int(next(csv.DictReader(stream))['keep_reuse'])
   for stage in ['calibration']+(['future']if keep else[]):
    filename='batches.csv.gz'if width==8 else'jobs.csv.gz';(episode/(stage+'.csv.gz')).write_bytes((child/f'{case}-{stage}-{copy}'/filename).read_bytes())
 plan=dict(sources=sources,selected_before_derivation_ns=time.time_ns(),raw_backing=str(backing),future_jobs=8192,scope='retrospective episode prediction errors; job and eight-job batch units remain distinct; unexecuted future outcomes stay unknown; no policy change or new savings credit',new_KVM_boots=0,new_agent_credit_ns=0)
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()));(out/'executed-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
