#!/usr/bin/env python3
"""Read completed KVM evidence; calculate costs without executing new guests."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def packed(path,data):path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--first-run',type=Path,required=True);p.add_argument('--second-run',type=Path,required=True);p.add_argument('--native-run',type=Path,required=True);p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();raw=a.out.absolute();raw.mkdir(parents=True,exist_ok=True);assert not(raw/'inputs').exists();inputs=raw/'inputs';inputs.mkdir()
 for label,source in [('first',a.first_run),('second',a.second_run),('native',a.native_run)]:
  target=inputs/label;target.mkdir()
  names=['state.json.gz','plan.json.gz','preparation.json.gz','supervisor-exit.json.gz','initial-readback-clock.json.gz','independent-controls.json.gz','report.csv.gz']
  cases=['copy-1-agent','copy-1-control']if label!='native'else['copy-1-native-original','copy-1-native-candidate','copy-2-native-candidate','copy-2-native-original']
  for case in cases:names.extend([case+'/batches.csv.gz',case+'-elapsed.json.gz'])
  for name in names:
   dest=target/name;dest.parent.mkdir(exist_ok=True);dest.write_bytes((source/name).read_bytes())
 packed(raw/'source-runs.json.gz',json.dumps(dict(first=str(a.first_run),second=str(a.second_run),native=str(a.native_run),actual_new_KVM_attempts=0)).encode())
 subprocess.run([sys.executable,HERE/'report.py',raw,'--report-dir',a.report_dir],check=True)
 subprocess.run([sys.executable,HERE/'audit.py',raw,'--report',a.report_dir/'results.csv'],check=True)
 for name in ['run.py','report.py','audit.py']:packed(raw/(name+'.gz'),(HERE/name).read_bytes())
if __name__=='__main__':main()
