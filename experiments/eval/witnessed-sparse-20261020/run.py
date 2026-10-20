#!/usr/bin/env python3
"""Price a witnessed read-only body with sparse owned input fields."""
import argparse,csv,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(value))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z');p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');p.add_argument('--jobs',type=int,default=4);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic()
 for name in ['run.py','report.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 for label,folder in [('scale','witnessed-scale-20261020'),('constants','witnessed-constants-20261020')]:packed(out/('prior-'+label+'.csv.gz'),(HERE.parent/folder/'results.csv').read_bytes())
 packed(out/'plan.json.gz',json.dumps(dict(function='get_rr_interval_fair',compiler=str(a.compiler.resolve()),selected_run=str(a.selected_run.resolve()),maximum_calls=16384,replays=16,blocks=32,copies=2,fallback='if either 16384-call copy refuses, run both copies with the existing 0/64/256/1024-call protocol and 256 replays; retain all scale refusals; no compiler or verifier change',scope='unchanged read-only Linux body; two aliasable arguments share one 280-byte stack allocation; 16 statically read bytes initialized from request seed; full native source differential, no scheduler integration or new compiler rule')).encode())
 functions=out/'functions.txt';functions.write_text('get_rr_interval_fair\n');packed(out/'functions.txt.gz',functions.read_bytes())
 protocols=[]
 for label,scale in [('timing',True),('timing-small',False)]:
  command=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/label),'--compiler',str(a.compiler.resolve()),'--selected-run',str(a.selected_run.resolve()),'--functions',str(functions),'--owned-sparse','--jobs',str(a.jobs),'--report-dir',str(ROOT/'.build/wk-whole-kernel/sparse-derived'/out.name/label)]
  if scale:command.append('--scale-counts')
  log=out/(label+'.log')
  with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
  packed(log.with_suffix('.log.gz'),log.read_bytes());log.unlink()
  if result.returncode:raise SystemExit('sparse fixture failed; raw retained')
  if scale:
   work=out/label/'work';frontier=work/'frontier';frontier.mkdir();selected=work/'selected'
   with(selected/'functions-0.tsv').open()as stream:all_functions=list(csv.DictReader(stream,delimiter='\t'))
   inputs=work/'frontier-input.tsv';inputs.write_text(''.join(r['id']+'\t'+r['function']+'\n'for r in all_functions))
   scan=subprocess.run([str(work/'filter'),str(inputs),str(selected),str(frontier),'--owned-sparse'],capture_output=True)
   packed(out/'frontier-filter.log.gz',scan.stdout+scan.stderr);scan.check_returncode()
   for name in ['eligibility.csv','owned-inputs.csv']:packed(out/('frontier-'+name+'.gz'),(frontier/name).read_bytes())
  with gzip.open(out/label/'report.csv.gz','rt')as stream:rows=list(csv.DictReader(stream))
  admitted=[r for r in rows if r['kind']=='admission'and r['status']=='admitted'];protocols.append(label);packed(out/'protocols.json.gz',json.dumps(protocols).encode())
  print(label+' complete; '+str(len(admitted))+'/2 admitted',flush=True)
  if len(admitted)==2:break
 else:raise SystemExit('both bounded fixtures refused; raw retained')
 functions.unlink()
 path=HERE.parent/'witnessed-void-20261020/audit.py';spec=importlib.util.spec_from_file_location('sparse_audit',path);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
 calls=audit.audit(out/protocols[-1],label='jit',function='get_rr_interval_fair');packed(out/'calls.json.gz',json.dumps(calls).encode())
 spec=importlib.util.spec_from_file_location('sparse_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 packed(out/'clock.json.gz',json.dumps(dict(elapsed_seconds=time.monotonic()-started,returncode=0)).encode())
if __name__=='__main__':main()
