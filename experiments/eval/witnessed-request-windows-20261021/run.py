#!/usr/bin/env python3
"""Read total request costs from the nineteen existing interleaved fixtures."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def capture_windows(out,sources):
 fixtures={}
 for source in sources.values():
  for pair in Path(source).glob('*/paired'):
   plan=json.loads(gzip.decompress((pair/'plan.json.gz').read_bytes()));name=plan['function'];fixtures[name]=dict(source_pair=str(pair),counts=plan['counts'],replays=plan['replays']);target=out/'cases'/name;target.mkdir(parents=True,exist_ok=True)
   for copy in [1,2]:(target/(str(copy)+'.csv.gz')).write_bytes((pair/('copy-'+str(copy))/'cases.csv.gz').read_bytes())
 return fixtures
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--report-dir',type=Path)
 for label,folder in [('pure','witnessed-untimed-pure'),('scale','witnessed-untimed-scale'),('leaf','witnessed-leaf-refresh')]:p.add_argument('--'+label+'-run',type=Path,default=ROOT/'results'/('wk-'+folder+'-20261021-01'))
 a=p.parse_args();out=a.out.resolve();out.mkdir();plan=dict(selected_before_read_ns=time.time_ns(),method='post-hoc measured-window accounting; no interpolation, new guest, compiler change or application benefit claim',sources={})
 for label in ['pure','scale','leaf']:
  source=getattr(a,label+'_run').resolve();(out/('source-'+label+'.csv.gz')).write_bytes((source/'report.csv.gz').read_bytes());plan['sources'][label]=str(source)
 plan['fixtures']=capture_windows(out,plan['sources'])
 (out/'plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode()))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 argv=[sys.executable,str(HERE/'report.py'),str(out)]
 if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
 subprocess.run(argv,cwd=ROOT,check=True)
if __name__=='__main__':main()
