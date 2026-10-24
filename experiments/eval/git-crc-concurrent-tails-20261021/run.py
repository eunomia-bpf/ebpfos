#!/usr/bin/env python3
"""Derive concurrent Git batch quantiles from retained KVM measurements."""
import argparse,csv,gzip,io,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-concurrent-20261021-02');p.add_argument('--report-dir',type=Path);a=p.parse_args();source=a.source_run.resolve();out=a.out.resolve();out.mkdir()
 plan=record(source/'plan.json.gz');state=record(source/'state.json.gz')
 if not state['complete']or not plan.get('balanced_subsets'):raise ValueError('requires completed balanced concurrent Git run')
 # Reuse the existing source reader's checks of actual workers, outputs and order.
 dest=ROOT/'.build/wk-whole-kernel/git-concurrent-tail-source'/out.name
 result=subprocess.run([sys.executable,HERE.parent/'git-crc-concurrent-20261021/report.py',source,'--report-dir',dest],capture_output=True,cwd=ROOT);(out/'source-reader.log.gz').write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode()
 (out/'source-report.csv.gz').write_bytes((source/'report.csv.gz').read_bytes())
 rows=[]
 for case in plan['cases']:
  for copy in [1,2]:
   with gzip.open(source/f'{case}-{copy}/batches.csv.gz','rt')as stream:rows.extend(dict(case=case,copy=copy,**row)for row in csv.DictReader(stream)if row['stage']=='timed')
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);(out/'source-batches.csv.gz').write_bytes(gzip.compress(stream.getvalue().encode()))
 packed(out/'plan.json.gz',dict(source_run=str(source),source_KVM_boots=state['KVM_boots'],cases=plan['cases'],copies=2,workers=plan['workers'],arms=plan['arms'],blocks=plan['blocks'],replays=plan['replays'],source_orders=plan['orders'],new_KVM_boots=0,selected_before_derivation_ns=time.time_ns(),scope='empirical nearest-rank p95 over96 complete Git batches and24 balanced four-replay block means; matched block ratios differ from ratios of separate batch quantiles; includes fork/exec,release,dispatch,waiting; exact checking after timing; existing forced four-byte replacement, no new agent decision or credit'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
if __name__=='__main__':main()
