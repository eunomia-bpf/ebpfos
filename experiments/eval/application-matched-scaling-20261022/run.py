#!/usr/bin/env python3
"""Read matched native application scaling from completed KVM runs."""
import argparse,gzip,json,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--git-run',type=Path,default=ROOT/'results/wk-git-crc-matched-cpu-20261022-01');p.add_argument('--openssl-run',type=Path,default=ROOT/'results/wk-openssl-cpu-scale-20261022-03');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args()
 out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(backing,target_is_directory=True);sources=[]
 for label,origin,guest in [('git',a.git_run,'mixed'),('openssl',a.openssl_run,'scale')]:
  origin=origin.absolute();state=json.loads(gzip.decompress((origin/'state.json.gz').read_bytes()));assert state['complete'];dest=out/label;dest.mkdir();sources.append(dict(label=label,source_run=str(origin),guest_prefix=guest))
  for name in ['plan.json.gz','state.json.gz','report.csv.gz']:(dest/name).write_bytes((origin/name).read_bytes())
  for copy in [1,2]:(dest/f'batches-{copy}.csv.gz').write_bytes((origin/f'{guest}-{copy}/batches.csv.gz').read_bytes())
 plan=dict(sources=sources,raw_backing=str(backing),selected_before_derivation_ns=time.time_ns(),intervals=[[1,8],[8,16],[1,16]],scope='matched-native scaling within each retained application/size/copy;caller populations measured in separate sequential stages,not simultaneous controls;no cross-application pooling',new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
