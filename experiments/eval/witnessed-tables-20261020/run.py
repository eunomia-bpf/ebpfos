#!/usr/bin/env python3
"""Compile and price a witnessed scalar-table reader with owned outputs."""
import argparse,csv,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T191837Z');p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');p.add_argument('--resume-after-timing',action='store_true',help='reuse completed timing receipts and continue source-call/readback stages');p.add_argument('--jobs',type=int,default=4);p.add_argument('--functions',type=Path,default=HERE/'functions.txt');p.add_argument('--report-dir',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=a.resume_after_timing);started=time.monotonic()
 if not a.resume_after_timing:packed(out/'plan.json.gz',dict(functions=a.functions.read_text().split(),compiler=str(a.compiler.resolve()),bounds=[16384,1024,64],selection='use largest bound with both compiled copies admitted; retain all attempts',scope='original source body and constant byte table; owned24-byte open_how and fixed output bytes; flags/mode/resolve exercise success/error cases; differential output hashes, not a byte-level proof',prior_runs=[str(p.resolve())for p in a.prior_run]))
 for n in ['run.py','report.py']:(out/(('resumed-'if a.resume_after_timing else'')+n+'.gz')).write_bytes(gzip.compress((HERE/n).read_bytes()))
 protocols=[];calls=[]
 for label,flag in [('scale','--scale-counts'),('small',None),('short','--short-counts')]:
  cmd=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/label),'--compiler',str(a.compiler.resolve()),'--selected-run',str(a.selected_run.resolve()),'--functions',str(a.functions.resolve()),'--owned-tables','--jobs',str(a.jobs),'--report-dir',str(ROOT/'.build/wk-whole-kernel/tables-derived'/out.name/label)]
  if flag:cmd.append(flag)
  log=out/(label+'.log');returncode=0
  if not(a.resume_after_timing and(out/label/'report.csv.gz').exists()):
   with log.open('wb')as stream:result=subprocess.run(cmd,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
   (out/(label+'.log.gz')).write_bytes(gzip.compress(log.read_bytes()));log.unlink();returncode=result.returncode
  protocols.append(label);packed(out/'protocols.json.gz',protocols)
  if returncode:
   with gzip.open(out/label/'manifest.csv.gz','rt')as f:failed=list(csv.DictReader(f))
   if failed and all(r['status']in ['compiler_failure','harness_stop']for r in failed):break
   raise SystemExit('fixture failure retained under '+str(out/label))
  with gzip.open(out/label/'report.csv.gz','rt')as f:rows=list(csv.DictReader(f))
  admitted=[r for r in rows if r['kind']=='admission'and r['status']=='admitted'];print(label+': '+str(len(admitted))+'/2 admitted',flush=True)
  if len(admitted)!=2*len(a.functions.read_text().split()):continue
  path=HERE.parent/'witnessed-void-20261020/audit.py';spec=importlib.util.spec_from_file_location('tables_call_audit',path);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
  for index,name in enumerate(a.functions.read_text().split()):calls.append(dict(protocol=label,**audit.audit(out/label,label='jit-'+str(index),function=name)))
  packed(out/'calls.json.gz',calls);break
 if calls:
  subprocess.run([sys.executable,str(HERE/'frontier.py'),str(out),protocols[-1]],cwd=ROOT,check=True)
  if a.functions.read_text().split()==['build_open_flags']:subprocess.run([sys.executable,str(HERE/'recipe.py'),str(out),protocols[-1]],cwd=ROOT,check=True)
  subprocess.run([sys.executable,str(HERE/'interleaved.py'),str(out),'--compiler',str(a.compiler.resolve()),'--selected-run',str(a.selected_run.resolve()),'--functions',str(a.functions.resolve())],cwd=ROOT,check=True)
 spec=importlib.util.spec_from_file_location('tables_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out,a.report_dir);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started,resumed_after_timing=a.resume_after_timing))
if __name__=='__main__':main()
