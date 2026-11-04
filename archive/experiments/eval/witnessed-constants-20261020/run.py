#!/usr/bin/env python3
"""Price four witnessed constant-return bodies, preserving their actual calls."""
import argparse,gzip,importlib.util,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
COHORTS={'scalar':['__x64_sys_rseq'],'void':['arch_cpu_idle_exit','arch_cpu_idle_prepare','sigaction_compat_abi']}
def packed(path,data):path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z');p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');p.add_argument('--jobs',type=int,default=4);a=p.parse_args();out=a.out.resolve();out.mkdir();start=time.monotonic()
 for name in ['run.py','report.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 packed(out/'plan.json.gz',json.dumps(dict(cohorts=COHORTS,source_run=str(a.selected_run.resolve()),compiler=str(a.compiler.resolve()),maximum_calls=16384,replays=16,blocks=32,copies=2,scope='four actual witnessed constant-return source bodies; missing effect attributes handled by fixture structural inspection; no compiler or source-instruction changes')).encode())
 path=HERE.parent/'witnessed-void-20261020/audit.py';spec=importlib.util.spec_from_file_location('constant_call_audit',path);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
 records=[];packed(out/'calls.json.gz',json.dumps(records).encode())
 for cohort,names in COHORTS.items():
  functions=out/(cohort+'-functions.txt');functions.write_text('\n'.join(names)+'\n');packed(functions.with_suffix('.txt.gz'),functions.read_bytes())
  command=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/cohort),'--functions',str(functions),'--selected-run',str(a.selected_run.resolve()),'--compiler',str(a.compiler.resolve()),'--jobs',str(a.jobs),'--scale-counts','--report-dir',str(ROOT/'.build/wk-whole-kernel/constants-derived'/out.name/cohort)]
  if cohort=='void':command.append('--pure-void')
  log=out/(cohort+'.log')
  with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
  packed(log.with_suffix('.log.gz'),log.read_bytes());log.unlink();functions.unlink()
  if result.returncode:raise SystemExit(cohort+' fixture failed; raw retained')
  print(cohort+' timings complete',flush=True)
  with gzip.open(out/cohort/'report.csv.gz','rt')as stream:
   import csv
   measured=list(csv.DictReader(stream))
  admitted=[{r['function']for r in measured if r['kind']=='admission'and r['repeat']==str(repeat)and r['status']=='admitted'}for repeat in (1,2)]
  for index,name in enumerate(names):
   if name not in admitted[0]&admitted[1]:continue
   record=audit.audit(out/cohort,label='jit-'+str(index),function=name);records.append(dict(cohort=cohort,**record));packed(out/'calls.json.gz',json.dumps(records,indent=2).encode())
  print(cohort+' source calls checked in native relocations and stock JIT',flush=True)
 spec=importlib.util.spec_from_file_location('constant_call_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
 packed(out/'clock.json.gz',json.dumps(dict(elapsed_seconds=time.monotonic()-start,returncode=0)).encode())
if __name__=='__main__':main()
