#!/usr/bin/env python3
"""Price an unchanged witnessed reader using owned data beyond the stack limit."""
import argparse,csv,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-eval-compiler-20261020-02');p.add_argument('--frontiers',action='store_true');p.add_argument('--report-dir',type=Path);p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();protocols=[]
 def command(label,argv):
  log=out/(label+'.log')
  with log.open('wb')as stream:r=subprocess.run(argv,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
  log.with_suffix('.log.gz').write_bytes(gzip.compress(log.read_bytes()));log.unlink();return r.returncode
 if a.frontiers:
  for mode in ['volatile','map']:
   if command('frontier-'+mode,[sys.executable,str(HERE.parent/'witnessed-volatile-20261020/frontier.py'),'--out',str(out/('frontier-'+mode)),'--source',str(a.selected_run.resolve()),'--mode',mode]):raise RuntimeError('host input frontier failed')
 packed(out/'plan.json.gz',dict(frontier_runs=[str(out/('frontier-'+mode))for mode in ['volatile','map']]if a.frontiers else[],function='get_rr_interval_rt',compiler=str(a.compiler.resolve()),policy_values=[0,1,2,3],source_global='sched_rr_timeslice',canonical_initializer=25,owned_bytes=16384,bounds=[16384,1024,64],scope='unchanged source body and original initialized integer global; fixture-owned data map, no native kernel global import; prepare only read bytes; no concurrent writer'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 for label,flag in [('scale','--scale-counts'),('small',None),('short','--short-counts')]:
  argv=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/label),'--compiler',str(a.compiler.resolve()),'--selected-run',str(a.selected_run.resolve()),'--functions',str(HERE/'functions.txt'),'--owned-map','--report-dir',str(ROOT/'.build/wk-whole-kernel/map-derived'/out.name/label)]
  if flag:argv.append(flag)
  rc=command(label,argv);protocols.append(label);packed(out/'protocols.json.gz',protocols)
  if rc:
   with gzip.open(out/label/'manifest.csv.gz','rt')as f:manifest=list(csv.DictReader(f))
   if manifest and all(r['status']in ['compiler_failure','harness_stop']for r in manifest):break
   raise RuntimeError('fixture failed; raw retained under '+label)
  with gzip.open(out/label/'report.csv.gz','rt')as f:rows=list(csv.DictReader(f))
  admitted=[r for r in rows if r['kind']=='admission'and r['status']=='admitted'];print(label+': '+str(len(admitted))+'/2 admitted',flush=True)
  if len(admitted)!=2:continue
  subprocess.run([sys.executable,str(HERE.parent/'witnessed-void-20261020/audit.py'),str(out/label),'--function','get_rr_interval_rt'],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
  argv=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/'untimed'),'--compiler',str(a.compiler.resolve()),'--selected-run',str(a.selected_run.resolve()),'--functions',str(HERE/'functions.txt'),'--owned-map','--short-counts','--outer-clock','--compile-only']
  if command('untimed',argv):raise RuntimeError('untimed preparation failed; raw retained')
  subprocess.run([sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/run.py'),'--out',str(out/'interleaved'),'--single-code',str(out/'untimed'),'--function','get_rr_interval_rt','--outer-only','--report-dir',str(ROOT/'.build/wk-whole-kernel/map-interleaved-derived'/out.name)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL);break
 subprocess.run([sys.executable,str(HERE/'report.py'),str(out),*(['--report-dir',str(a.report_dir)]if a.report_dir else[])],cwd=ROOT,check=True);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
if __name__=='__main__':main()
