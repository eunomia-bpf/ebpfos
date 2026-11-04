#!/usr/bin/env python3
"""Compare eligible HPET/TSC clocks with identical witnessed benchmark binaries."""
import argparse,gzip,json,subprocess,sys,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--normal-run',type=Path,default=ROOT/'results/wk-witnessed-normalized-time-20261021-01');p.add_argument('--sched-run',type=Path,default=ROOT/'results/wk-witnessed-sched-graph-20261021-02');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='hpet');packed(out/'state.json.gz',state);packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),clocks=['hpet','tsc'],normal_run=str(a.normal_run.resolve()),sched_run=str(a.sched_run.resolve()),counts=[0,1,16,64,256,1024,4096,16384],scope='exact same native/controller and BPF object bytes under two explicitly selected eligible Linux clock sources; complete private witnessed inputs; full request costs and inclusive marginal prices; no new function coverage,agent decision,compiler rule or verifier change'))
 for name in ['run.py','report.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 errors=[]
 try:
  for clock in ['hpet','tsc']:
   state['phase']=clock;packed(out/'state.json.gz',state);argv=[sys.executable,HERE.parent/'witnessed-request-scale-20261021/run.py','--out',out/clock,'--normal-run',a.normal_run.resolve(),'--sched-run',a.sched_run.resolve(),'--work-root',a.work_root.resolve(),'--clock',clock,'--report-dir',ROOT/'.build/wk-whole-kernel/clock-scale-child'/out.name/clock];result=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(clock+'-run.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));child=record(out/clock/'state.json.gz');state['KVM_boots']+=child['KVM_boots']
   if not child['complete']or result.returncode:errors.append(dict(clock=clock,returncode=result.returncode,error=child.get('error','child incomplete')))
   packed(out/'state.json.gz',state);print(clock+' reported',flush=True)
  names={'normal-control','sched-control','normal.o','sched.o','normal/native.o','normal/native-source.o','sched/native.o','sched/native-source.o'};left=retained_work_members(out/'hpet',names);right=retained_work_members(out/'tsc',names);checks=[dict(artifact=name,bytes=len(left[name]),byte_equal=left[name]==right[name])for name in sorted(names)];packed(out/'clock-input-readback.json.gz',checks)
  if not all(r['byte_equal']for r in checks):errors.append(dict(stage='binary comparison',error='clock classes did not reuse identical controller/source bytes'))
  state.update(complete=not errors,phase='complete'if not errors else'reported actual failure')
 except Exception as error:errors.append(dict(error=str(error)));state['phase']='stopped';(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  state['errors']=errors;packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started));argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
