#!/usr/bin/env python3
"""Derive slower-batch costs from the existing KVM concurrent cohort."""
import argparse,csv,gzip,io,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-concurrent-20261021-03');p.add_argument('--report-dir',type=Path);a=p.parse_args();source=a.source_run.resolve();out=a.out.resolve();out.mkdir()
 plan=record(source/'plan.json.gz');state=record(source/'state.json.gz')
 if not state['complete']:raise ValueError('source concurrent run is incomplete')
 overrides=record(source/'copy-overrides.json.gz')if(source/'copy-overrides.json.gz').exists()else{};rows=[]
 for copy in [1,2]:
  guest=source/overrides.get(str(copy),f'copy-{copy}')
  for fixture,function in plan['functions'].items():
   with gzip.open(guest/(fixture+'-cases.csv.gz'),'rt')as stream:
    rows.extend(dict(fixture=fixture,function=function,copy=copy,**r)for r in csv.DictReader(stream)if r['count']=='1024')
 text=io.StringIO(newline='');writer=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);(out/'source.csv.gz').write_bytes(gzip.compress(text.getvalue().encode()))
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(dict(source_run=str(source),clock=plan['clock'],functions=plan['functions'],arms=plan['arms'],new_KVM_boots=0,selected_before_derivation_ns=time.time_ns(),scope='empirical nearest-rank batch quantiles over 48 balanced blocks; count1024 only; parent batch timing includes coordination,recipe,loop/hash,test API and clock brackets; not individual-request latency or a population bound')).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
if __name__=='__main__':main()
