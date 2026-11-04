#!/usr/bin/env python3
"""Check the short-call result's sensitivity to actual zero CPU readings."""
import argparse,gzip,json,subprocess,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-short-batch-20261022-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);snap=out/'snapshots';snap.mkdir();assert record(a.source_run/'state.json.gz')['complete'];plan=record(a.source_run/'plan.json.gz');(snap/'source-plan.json.gz').write_bytes((a.source_run/'plan.json.gz').read_bytes());(out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(dict(source_run=str(a.source_run.absolute()),source_KVM_guests=2,new_KVM_boots=0,scope='post hoc sensitivity only;primary rows remain unchanged;remove whole paired blocks for all four arms when any worker in either count window has zero task-clock;no claim of timer cause or accuracy,no new coverage or agent credit')).encode()))
 for copy in [1,2]:
  for label in plan['functions']:
   for suffix in ['cases','workers']:
    name=f'copy-{copy}/{label}-{suffix}.csv.gz';target=snap/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((a.source_run/name).read_bytes())
 for name in ['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:archive.add(snap,arcname='snapshots')
 (out/'work.tar.gz.partial').replace(out/'work.tar.gz');(out/'state.json.gz').write_bytes(gzip.compress(json.dumps(dict(complete=True,new_KVM_boots=0)).encode()));subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
