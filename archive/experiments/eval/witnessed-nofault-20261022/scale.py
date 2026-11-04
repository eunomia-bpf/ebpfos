#!/usr/bin/env python3
"""Use the existing CPU scale controller for this one new read-only fixture."""
import argparse,gzip,importlib.util,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members,CANONICAL

def packed(p,value):p.write_bytes(gzip.compress(json.dumps(value).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,required=True);p.add_argument('--raw-root',type=Path);p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));a=p.parse_args();out=a.out.absolute();out.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix=a.source_run.name+'-CPU-',dir=a.work_root));(out/'work').symlink_to(work,target_is_directory=True);source=a.source_run.absolute();state=dict(complete=False,KVM_boots=0,phase='restore',runner_pid=os.getpid());packed(out/'state.json.gz',state);started=time.monotonic_ns();label='nofault-addrs'
 plan=dict(raw_backing=str(out.resolve()),sources={label:str(source)},functions={label:'copy_from_kernel_nofault_allowed'},counts=[0,1,1024,16384],workers=[8,16],max_workers=16,guest_cpus=8,clock='hpet',copies=2,blocks=48,replays=16,arms=['native','compiled-a','compiled-b','compiled-c'],controlled_names=1,selected_before_scale_ns=time.time_ns(),cpu_clock='PERF_COUNT_SW_TASK_CLOCK',scope='zero-boot-CPU address-value predicate;same compiled/native objects as paired run;unchanged C++ CPU controller;private compiled instances,16 callers oversubscribe8 guest CPUs;recipe,loop,test API and accounting work included;guest task-clock may include host descheduling;no isolated body,binding or application-benefit claim')
 packed(out/'plan.json.gz',plan);(out/'scale.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));controller=ROOT/'archive/experiments/eval/witnessed-cpu-scale-20261022/control.cpp';(out/'control.cpp.gz').write_bytes(gzip.compress(controller.read_bytes()))
 def command(name,argv):
  r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(name+'.json.gz'),dict(argv=list(map(str,argv)),returncode=r.returncode));r.check_returncode();return r
 try:
  context=record(source/'untimed/context.json.gz');(out/(label+'-context.json.gz')).write_bytes((source/'untimed/context.json.gz').read_bytes());(work/(label+'.o')).write_bytes(gzip.decompress((source/'untimed/0.o.gz').read_bytes()));native=work/label;native.mkdir();restored=retained_work_members(source/'untimed',{'native.o','native-source.o'})
  for name,data in restored.items():(native/name).write_bytes(data)
  (native/'paired-control.cpp').write_bytes(gzip.decompress((source/'paired/control.cpp.gz').read_bytes()));command('controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',native,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',controller,native/'native.o',native/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/(label+'-control')]);packed(out/'input-readback.json.gz',dict(compiled_bytes_equal=(work/(label+'.o')).read_bytes()==gzip.decompress((source/'untimed/0.o.gz').read_bytes()),native_bytes_equal=all((native/n).read_bytes()==b for n,b in restored.items()),CXX_controller_byte_equal=True,native_source_run=str(source)))
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('readonly_scale_guest',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));path=ROOT/'archive/experiments/eval/witnessed-request-scale-20261021/run.py';spec=importlib.util.spec_from_file_location('readonly_scale_launch',path);launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch);(out/'shared-launch.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={label+'.o':work/(label+'.o'),label+'-control':work/(label+'-control')}
  for copy in [1,2]:
   state.update(phase='copy-'+str(copy),KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,work,Path(context['image']),files,launch.launch(copy,[label],'hpet'),'copy-'+str(copy),timeout=1800)
   if gzip.decompress((out/('copy-'+str(copy))/(label+'-control.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError('copy-'+str(copy)+' stopped at actual failure')
  path=ROOT/'archive/experiments/eval/witnessed-fault-scale-20261021/audit.py';spec=importlib.util.spec_from_file_location('readonly_scale_calls',path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out);state.update(phase='archiving')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in work.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
