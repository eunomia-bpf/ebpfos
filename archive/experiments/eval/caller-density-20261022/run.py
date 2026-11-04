#!/usr/bin/env python3
"""Snapshot the saved eight-CPU function and Git scale traces; no guest run."""
import argparse,gzip,json,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--function-run',type=Path,default=ROOT/'results/wk-witnessed-scale-cohort-20261022-01');p.add_argument('--application-run',type=Path,default=ROOT/'results/wk-git-crc-mixed-scale-20261021-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve()));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(backing,target_is_directory=True)
 sources={'functions':a.function_run.absolute(),'application':a.application_run.absolute()}
 for label,source in sources.items():
  if not record(source/'state.json.gz')['complete']:raise ValueError(label+' is incomplete')
  dest=out/label;dest.mkdir()
  for name in ['plan.json.gz','state.json.gz','report.csv.gz']:(dest/name).write_bytes((source/name).read_bytes())
  if label=='functions':
   plan=record(source/'plan.json.gz');overrides=record(source/'copy-overrides.json.gz')if(source/'copy-overrides.json.gz').exists()else{}
   for copy in [1,2]:
    (dest/f'copy-{copy}').mkdir()
    for fixture in plan['functions']:
     name=fixture+'-cases.csv.gz';(dest/f'copy-{copy}'/name).write_bytes((source/overrides.get(str(copy),f'copy-{copy}')/name).read_bytes())
  else:
   for copy in [1,2]:(dest/f'copy-{copy}.csv.gz').write_bytes((source/f'mixed-{copy}/batches.csv.gz').read_bytes())
 plan=dict(selected_before_derivation_ns=time.time_ns(),sources={k:str(v)for k,v in sources.items()},raw_backing=str(backing),workers=[8,16],guest_cpus=8,scope='active caller count on fixed eight guest CPUs; existing resident instances stay loaded; all signed changes retained; function and application timings remain distinct',new_KVM_boots=0,new_agent_credit_ns=0)
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()));(out/'executed-run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
