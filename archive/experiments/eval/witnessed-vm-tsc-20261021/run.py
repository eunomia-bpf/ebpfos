#!/usr/bin/env python3
"""Measure fresh TSC request-size curves for unchanged original VM accounting."""
import argparse,csv,gzip,importlib.util,io,json,subprocess,sys,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-witnessed-vm-stat-20261021-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();state=dict(complete=False,KVM_boots=0,phase='prepare');packed(out/'state.json.gz',state)
 plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(a.source_run.resolve()),clocks=['tsc'],counts=[0,1,16,64,256,1024,4096,16384],controlled_names=26,scope='exact existing VM accounting BPF/native objects; complete private1216-byte source object,16 flag/eight page classes and all four counter readbacks; clock classes kept separate; no new function coverage,source/pass/verifier changes or agent decision; TSC eligibility checked without forcing it, at most one clock-only retry')
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 errors=[];catalog=None
 try:
  a.work_root.mkdir(parents=True,exist_ok=True);s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=['fixture','function','source_run'],lineterminator='\n');writer.writeheader();writer.writerow(dict(fixture='vmstat',function='vm_stat_account',source_run=str(a.source_run.resolve())));data=s.getvalue().encode();(out/'catalog.csv.gz').write_bytes(gzip.compress(data))
  with tempfile.NamedTemporaryFile(prefix=out.name+'-',suffix='.csv',dir=a.work_root,delete=False)as stream:catalog=Path(stream.name);stream.write(data)
  for clock in plan['clocks']:
   state['phase']=clock;packed(out/'state.json.gz',state);argv=[sys.executable,HERE.parent/'witnessed-request-scale-20261021/run.py','--out',out/clock,'--catalog',catalog,'--clock',clock,'--controlled-names','26','--work-root',a.work_root.resolve(),'--report-dir',ROOT/'.build/wk-whole-kernel/vm-tsc-child'/out.name/clock];result=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(clock+'-run.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));child=record(out/clock/'state.json.gz');state['KVM_boots']+=child['KVM_boots'];packed(out/'state.json.gz',state)
   if not child['complete']and any(gzip.decompress(path.read_bytes()).strip()==b'0'for path in(out/clock).glob('copy-*/vmstat-control.rc.gz')):
    helper=HERE.parent/'witnessed-request-scale-20261021/audit.py';spec=importlib.util.spec_from_file_location('vm_partial_clock_readback',helper);audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit);calls=audit.audit(out/clock);packed(out/(clock+'-partial-source-readback.json.gz'),dict(calls=calls,new_KVM_boots=0,scope='captured source transfers from successful copies of incomplete clock class; no timing or program changes'))
    reader=subprocess.run([sys.executable,HERE.parent/'witnessed-request-scale-20261021/report.py',out/clock,'--report-dir',ROOT/'.build/wk-whole-kernel/vm-tsc-partial-child'/out.name/clock],cwd=ROOT,capture_output=True);(out/(clock+'-partial-reader.log.gz')).write_bytes(gzip.compress(reader.stdout+reader.stderr));reader.check_returncode()
   if not child['complete']or result.returncode:errors.append(dict(clock=clock,returncode=result.returncode,error=child.get('error','child incomplete')))
   print(clock+' reported',flush=True)
  names={'vmstat-control','vmstat.o','vmstat/native.o','vmstat/native-source.o'};left=retained_work_members(out/'tsc',names);right=retained_work_members(ROOT/'results/wk-witnessed-vm-scale-20261021-01/tsc',names);checks=[dict(artifact=name,bytes=len(left[name]),byte_equal=left[name]==right[name])for name in sorted(names)];packed(out/'prior-input-readback.json.gz',checks)
  if not all(r['byte_equal']for r in checks):errors.append(dict(stage='binary comparison',error='follow-up and prior TSC study did not reuse identical controller/source bytes'))
  state.update(complete=not errors,phase='complete'if not errors else'reported actual refusal')
 except Exception as error:errors.append(dict(error=str(error)));state['phase']='stopped';(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  if catalog is not None:catalog.unlink(missing_ok=True)
  state['errors']=errors;packed(out/'state.json.gz',state);argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
