#!/usr/bin/env python3
"""Inspect task-clock values and enabled/running intervals on unchanged fixtures."""
import argparse,gzip,importlib.util,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members,CANONICAL

def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--scale-run',type=Path,default=ROOT/'results/wk-witnessed-cpu-scale-20261022-02');p.add_argument('--readonly-run',type=Path,default=ROOT/'results/wk-witnessed-readonly-20261022-01');p.add_argument('--short-run',type=Path,default=ROOT/'results/wk-witnessed-short-batch-20261022-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--jobs',type=int,default=os.cpu_count());p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True);started=time.monotonic_ns();state=dict(complete=False,KVM_boots=0,phase='restore',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 old=record(a.scale_run/'plan.json.gz');functions=dict(old['functions']);functions['dentry']='d_op_flags';plan=dict(functions=functions,max_workers=16,guest_cpus=8,counts=[0,16,64,256],workers=[8,16],replays=64,blocks=48,copies=2,clock='hpet',cpu_clock='PERF_COUNT_SW_TASK_CLOCK',selected_before_run_ns=time.time_ns(),scale_run=str(a.scale_run.absolute()),readonly_run=str(a.readonly_run.absolute()),controlled_names=28,source_changes=0,new_agent_decisions=0,read_format='TOTAL_TIME_ENABLED|TOTAL_TIME_RUNNING',counter_read_bytes=24,source_short_run=str(a.short_run.absolute()),scope='same28 compiled/native objects and0/16/64/256 recipes as prior short-call study;counter read format now includes time-enabled/time-running and all before/after values are retained;no data discarded or rescaled;no new price,clock accuracy or cause claim;16 callers share8 guest CPUs');packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 for name in ['run.py','report.py','audit.py','control.cpp','supervise.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();return r
 try:
  names={n for label in old['functions']for n in [label+'.o',label+'/native.o',label+'/native-source.o',label+'/paired-control.cpp']};data=retained_work_members(a.scale_run,names);new=a.readonly_run/'cpu-scale';extra=retained_work_members(new,{'dentry.o','dentry/native.o','dentry/native-source.o','dentry/paired-control.cpp'});data.update(extra)
  for name,b in data.items():p=w/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  images=set()
  for label in functions:
   context=(a.scale_run if label!='dentry'else new)/(label+'-context.json.gz');(out/(label+'-context.json.gz')).write_bytes(context.read_bytes());images.add(record(context)['image'])
  if len(images)!=1:raise ValueError('fixture images differ')
  packed(out/'input-readback.json.gz',dict(files=len(data),compiled_and_native_bytes_equal=all((w/name).read_bytes()==b for name,b in data.items()),functions=28))
  def compile_control(label):
   native=w/label;command(label+'-controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',native,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'control.cpp',native/'native.o',native/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/(label+'-control')])
  state.update(phase='compile controllers');packed(out/'state.json.gz',state)
  with ThreadPoolExecutor(max_workers=max(1,a.jobs))as pool:list(pool.map(compile_control,functions))
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';transport=module(path,'single_call_transport');(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));path=ROOT/'archive/experiments/eval/witnessed-request-scale-20261021/run.py';launch=module(path,'single_call_launch');(out/'launch.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={name:w/name for label in functions for name in [label+'.o',label+'-control']}
  for copy in [1,2]:
   label='copy-'+str(copy);parts=list(functions)[::1 if copy==1 else-1];state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,w,Path(next(iter(images))),files,launch.launch(copy,parts,'hpet'),label,timeout=3600)
   for part in parts:
    rc=out/label/(part+'-control.rc.gz')
    if not rc.exists()or gzip.decompress(rc.read_bytes()).strip()!=b'0':raise RuntimeError(label+'/'+part+' stopped;see actual raw failure')
   print(label+' complete',flush=True)
  state.update(phase='JIT readback');packed(out/'state.json.gz',state)
  path=ROOT/'archive/experiments/eval/witnessed-fault-scale-20261021/audit.py';module(path,'short_batch_JIT').audit(out);state.update(phase='archiving')
 except Exception as e:state.update(error=str(e),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(e),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started))
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if state['complete']:subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if state['complete']:
  subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
  subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
