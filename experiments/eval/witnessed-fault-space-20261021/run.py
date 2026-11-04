#!/usr/bin/env python3
"""Compile and price the unchanged witnessed scalar address classifier."""
import argparse,csv,gzip,io,json,subprocess,sys,tarfile,tempfile,time,traceback,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];FUNCTION='fault_in_kernel_space'
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);p.add_argument('--resume-preparation',action='store_true',help='finish an existing, unexecuted preparation');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=a.resume_preparation);a.work_root.mkdir(parents=True,exist_ok=True)
 state=dict(complete=False,compiled=False,KVM_boots=0,phase='compile');packed(out/'state.json.gz',state);plan=dict(function=FUNCTION,selected_before_run_ns=time.time_ns(),clocks=['tsc','hpet'],counts=[0,1,16,64,256,1024,4096,16384],baseline_controlled_names=26,denominator=279,address_classes=16,scope='original canonical scalar body; private numeric address values only, no address dereference; low/user/kernel and vsyscall-page boundaries; no native kernel context or hook; recipe,loop,test API included; clock classes separate; no compiler/pass/verifier changes or agent credit');packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py','native-check.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  argv=list(map(str,argv));start=time.monotonic();result=subprocess.run(argv,cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));packed(out/(label+'.json.gz'),dict(argv=argv,returncode=result.returncode,seconds=time.monotonic()-start));result.check_returncode();return result.stdout
 try:
  if(out/'untimed').exists():(out/'untimed').rename(out/'untimed-default-recipe')
  roster=list(csv.DictReader((ROOT/'archive/history/wk-runs/wk-20261021T062848Z-admitted-sources-01.csv').open()));source=next(r for r in roster if r['function']==FUNCTION);packed(out/'source-record.json.gz',source)
  with zipfile.ZipFile(ROOT/'results/wk-20261021T062848Z/admitted-sources.zip')as archive:(out/'source.bc.gz').write_bytes(archive.read(source['member']))
  names=out/'functions.txt';names.write_text(FUNCTION+'\n');command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',a.compiler.resolve(),'--functions',names,'--work-root',a.work_root.resolve(),'--source-ir',out/'source.bc.gz','--compiled-unit-bodies','--compose-ir','--outer-clock','--compile-only','--scale-counts']);state['compiled']=True
  native=Path(tempfile.mkdtemp(prefix=out.name+'-native-',dir=a.work_root));(out/'native').mkdir();(out/'native/work').symlink_to(native,target_is_directory=True)
  source_work=out/'untimed/work'
  command('native-checker',['clang++-18','-O2','-Wall','-Wextra','-Werror',HERE/'native-check.cpp',source_work/'native.o',source_work/'native-source.o','-o',native/'check']);checked=command('native-differential',[native/'check']);(out/'native.csv.gz').write_bytes(gzip.compress(checked));state['native_checked']=len(list(csv.DictReader(io.StringIO(checked.decode()))))
  with tarfile.open(out/'native/work.tar.gz','w:gz')as archive:
   for entry in native.iterdir():archive.add(entry,arcname='work/'+entry.name)
  # The curve controller includes this existing support source; no paired run is claimed.
  (out/'paired').mkdir();(out/'paired/control.cpp.gz').write_bytes(gzip.compress((HERE.parent/'witnessed-tnum-paired-20261020/control.cpp').read_bytes()))
  catalog=out/'catalog.csv';catalog.write_text('fixture,function,source_run\nfaultspace,'+FUNCTION+','+str(out)+'\n');(out/'catalog.csv.gz').write_bytes(gzip.compress(catalog.read_bytes()))
  errors=[]
  for clock in plan['clocks']:
   state['phase']=clock;packed(out/'state.json.gz',state)
   try:command(clock+'-run',[sys.executable,HERE.parent/'witnessed-request-scale-20261021/run.py','--out',out/clock,'--catalog',catalog,'--clock',clock,'--controlled-names','27','--work-root',a.work_root.resolve(),'--report-dir',ROOT/'.build/wk-whole-kernel/fault-space-child'/out.name/clock])
   except subprocess.CalledProcessError as error:errors.append(dict(clock=clock,error=str(error)))
   child=record(out/clock/'state.json.gz');state['KVM_boots']+=child['KVM_boots'];packed(out/'state.json.gz',state)
   if not child['complete']:errors.append(dict(clock=clock,error=child.get('error','incomplete')))
  sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
  names={'faultspace-control','faultspace.o','faultspace/native.o','faultspace/native-source.o'};left=retained_work_members(out/'tsc',names);right=retained_work_members(out/'hpet',names);checks=[dict(artifact=name,bytes=len(left[name]),byte_equal=left[name]==right[name])for name in sorted(names)];packed(out/'clock-input-readback.json.gz',checks)
  if not all(r['byte_equal']for r in checks):errors.append(dict(error='clock classes did not reuse exact binaries'))
  state.update(complete=not errors,errors=errors,phase='complete'if not errors else'reported actual refusal')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  packed(out/'state.json.gz',state);argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
