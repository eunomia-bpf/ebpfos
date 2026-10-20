#!/usr/bin/env python3
"""Scale the twelve already priced owned fixtures without changing Linux bodies."""
import argparse,csv,gzip,importlib.util,io,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(value))
def table(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def controls(out):
 started=time.monotonic();plans=[];packed(out/'control-orchestrator.py.gz',Path(__file__).read_bytes())
 for item in json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()))['cohorts']:
  cohort=item['cohort']
  if not any(r['kind']=='admission' and r['status']=='load_failure'for r in table(out/cohort/'report.csv.gz')):continue
  command=[part for part in item['command']if part!='--scale-counts'];command[command.index('--out')+1]=str(out/(cohort+'-small'));command[command.index('--report-dir')+1]=str(ROOT/'.build/wk-whole-kernel/scale-derived'/out.name/(cohort+'-small'))
  plan=dict(cohort=cohort,label=cohort+'-small',command=command,scope='same reindexed selection and frozen source/compiler, prior 1024-call/256-replay protocol');plans.append(plan);packed(out/'controls.json.gz',json.dumps(plans,indent=2).encode())
  print(cohort+' small-bound control starting',flush=True)
  log=out/(cohort+'-small.log')
  with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
  packed(log.with_suffix('.log.gz'),log.read_bytes());log.unlink();plan['returncode']=result.returncode;packed(out/'controls.json.gz',json.dumps(plans,indent=2).encode());packed(out/'control-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started)).encode())
  if result.returncode:raise SystemExit(cohort+' small-bound control failed')
  print(cohort+' small-bound control complete',flush=True)
def audit_void(out):
 path=HERE.parent/'witnessed-void-20261020/audit.py';spec=importlib.util.spec_from_file_location('scaled_void_audit',path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out/'void',label='jit-scale')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z');p.add_argument('--jobs',type=int,default=4);p.add_argument('--controls-only',action='store_true',help='append small-bound controls to a completed scaling run')
 defaults={'pure':'wk-witnessed-pure-20261020-16','memory':'wk-witnessed-memory-20261020-02','signal':'wk-witnessed-signal-20261020-01','writes':'wk-witnessed-writes-20261020-03','void':'wk-witnessed-void-20261020-01'}
 for cohort,raw in defaults.items():p.add_argument('--'+cohort+'-run',type=Path,default=ROOT/'results'/raw)
 a=p.parse_args();out=a.out.resolve()
 if a.controls_only:
  controls(out)
  audit_void(out)
  packed(out/'executed-report.py.gz',(HERE/'report.py').read_bytes())
  spec=importlib.util.spec_from_file_location('witnessed_scale_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out);return
 out.mkdir();started=time.monotonic();plans=[]
 for name in ('run.py','report.py'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 for cohort in defaults:
  source=getattr(a,cohort+'_run').resolve();rows=table(source/'report.csv.gz')
  populations=[{r['function']for r in rows if r['kind']=='admission' and r['repeat']==str(repeat) and r['status']=='admitted'}for repeat in (1,2)]
  names=sorted(populations[0]&populations[1]-({'siginfo_layout'}if cohort=='pure'else set()))
  if not names:raise ValueError('no already admitted '+cohort+' fixtures')
  path=out/(cohort+'-functions.txt');path.write_text('\n'.join(names)+'\n')
  mode={'memory':'--owned-memory','signal':'--signal-inputs','writes':'--owned-writes','void':'--pure-void'}.get(cohort)
  command=[sys.executable,str(HERE.parent/'witnessed-pure-20261020/run.py'),'--out',str(out/cohort),'--source-ir',str(source/'source.bc.gz'),'--functions',str(path),'--scale-counts','--jobs',str(a.jobs),'--compiler',str(a.compiler.resolve()),'--report-dir',str(ROOT/'.build/wk-whole-kernel/scale-derived'/out.name/cohort)]
  if mode:command.append(mode)
  plans.append(dict(cohort=cohort,source_run=str(source),functions=names,command=command))
  packed(out/'plan.json.gz',json.dumps(dict(cohorts=plans,maximum=16384,replays=16,blocks=32,repeats=2,scope='previously priced fixtures only; signal recipe replaces its earlier default-case pure fixture; no coverage gain'),indent=2).encode())
  print(cohort+' starting',flush=True)
  with (out/(cohort+'.log')).open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
  packed(out/(cohort+'.log.gz'),(out/(cohort+'.log')).read_bytes());(out/(cohort+'.log')).unlink()
  packed(out/'attempt-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started,last_cohort=cohort,returncode=result.returncode)).encode())
  if result.returncode:raise SystemExit(cohort+' failed; retain actual outputs')
  print(cohort+' complete',flush=True)
 controls(out)
 audit_void(out)
 packed(out/'executed-report.py.gz',(HERE/'report.py').read_bytes())
 spec=importlib.util.spec_from_file_location('witnessed_scale_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
if __name__=='__main__':main()
