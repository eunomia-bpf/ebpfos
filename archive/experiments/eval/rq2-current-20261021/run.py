#!/usr/bin/env python3
"""Snapshot existing RQ2 measurements; no new compilation or guest execution."""
import argparse,csv,gzip,io,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
FOLDERS=dict(inherited='rq2-intake',tsc='witnessed-tsc-cohort',inode='witnessed-inode-scale',vm='witnessed-vm-scale',anon='witnessed-anon-merge',anon_scale='witnessed-anon-scale',concurrent='witnessed-concurrent-batches',stateful='witnessed-stateful-concurrent',anon_concurrent='witnessed-anon-concurrent',git_size='git-crc-size',git_concurrent='git-crc-concurrent',git_delta='git-crc-delta-concurrent',reuse='git-crc-conditional-reuse',fresh_reuse='git-crc-fresh-reuse',name_int='witnessed-name-to-int',name_scale='witnessed-name-scale',name_concurrent='witnessed-name-concurrent',fresh_delta='git-crc-fresh-delta',matched_delta='git-crc-matched-delta',vm_tsc='witnessed-vm-tsc',git_mixed='git-crc-mixed-concurrent',mixed_reuse='git-crc-mixed-reuse',git_mixed_scale='git-crc-mixed-scale',eight_reuse='git-crc-eight-reuse',fault_space='witnessed-fault-space',fault_concurrent='witnessed-fault-concurrent',fault_scale='witnessed-fault-scale',scale_cohort='witnessed-scale-cohort',large_eight='git-crc-large-eight',long_reuse='git-crc-long-reuse',cpu_scale='witnessed-cpu-scale',git_cpu='git-crc-cpu-scale',openssl_cpu='openssl-cpu-scale',matched_git='git-crc-matched-cpu',ro='witnessed-readonly')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--runs-root',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();sources=[]
 for label,folder in FOLDERS.items():
  if a.runs_root:source=a.runs_root.resolve()/folder/'report.csv.gz'
  elif label=='inherited':source=ROOT/'results/wk-rq2-intake-20261021-02/report.csv.gz'
  else:source=HERE.parent/(folder+('-20261022'if label in ['scale_cohort','large_eight','long_reuse','cpu_scale','git_cpu','openssl_cpu','matched_git','ro']else'-20261021'))/'results.csv'
  fact=dict(label=label,source=str(source.relative_to(ROOT))if source.is_relative_to(ROOT)else str(source),available=source.exists())
  if fact['available']:
   data=source.read_bytes();data=gzip.decompress(data)if source.suffix=='.gz'else data
   (out/(label+'.csv.gz')).write_bytes(gzip.compress(data));fact['rows']=len(list(csv.DictReader(io.StringIO(data.decode()))))
  sources.append(fact)
 plan=dict(sources=sources,selected_before_rejoin_ns=time.time_ns(),request_counts=[0,1,1024,16384],new_KVM_boots=0,scope='snapshot rejoin; traced body classes, controlled request windows, concurrent batches, complete applications and bounded agent ledgers remain separate; preserve partial clocks; no pooled coverage or price')
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(argv,cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
if __name__=='__main__':main()
