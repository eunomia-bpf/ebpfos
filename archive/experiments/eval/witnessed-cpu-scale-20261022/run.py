#!/usr/bin/env python3
"""Measure worker CPU demand and parent wall makespan for all27 frozen functions."""
import argparse,csv,gzip,importlib.util,io,json,os,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members,CANONICAL
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
shared_path=HERE.parent/'witnessed-request-scale-20261021/run.py'
shared_spec=importlib.util.spec_from_file_location('concurrent_clock_transport',shared_path);shared=importlib.util.module_from_spec(shared_spec);shared_spec.loader.exec_module(shared)
launch=shared.launch;refused_clock=shared.refused_clock;retry_clock_guest=shared.retry_clock_guest
def archive_work(out,work,raw_backing,state):
 # A completed state promises a closed,readable archive to downstream readers.
 state['complete']=False;packed(out/'state.json.gz',state)
 temporary=raw_backing/'work.tar.gz.partial'
 with tarfile.open(temporary,'w:gz')as archive:
  for entry in work.iterdir():
   if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
 temporary.replace(raw_backing/'work.tar.gz')
 if state.get('phase')=='archiving':state.update(complete=True,phase='complete')
 packed(out/'state.json.gz',state)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--catalog-run',type=Path,default=ROOT/'results/wk-witnessed-tsc-cohort-20261021-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));
 for label,default in [('inode','wk-witnessed-inode-flags-20261021-02'),('vm','wk-witnessed-vm-stat-20261021-01'),('anon','wk-witnessed-anon-merge-20261021-01'),('name','wk-witnessed-name-to-int-20261021-01'),('fault','wk-witnessed-fault-space-20261021-01')]:p.add_argument('--'+label+'-run',type=Path,default=ROOT/'results'/default)
 p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);a=p.parse_args();a.clock='hpet';out=a.out.absolute();out.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);w=Path(mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve()));(out/'work').symlink_to(w,target_is_directory=True);started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='restore');packed(out/'state.json.gz',state)
 catalog=list(csv.DictReader(gzip.open(a.catalog_run/'catalog.csv.gz','rt')))
 for label,function in [('inode','d_flags_for_inode'),('vm','vm_stat_account'),('anon','is_mergeable_anon_vma'),('name','name_to_int'),('fault','fault_in_kernel_space')]:catalog.append(dict(fixture=label,function=function,source_run=str(getattr(a,label+'_run').resolve())))
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=['fixture','function','source_run'],lineterminator='\n');writer.writeheader();writer.writerows(catalog);(out/'catalog.csv.gz').write_bytes(gzip.compress(stream.getvalue().encode()))
 # Keep large compressed guest output under results through explicit raw links.
 # This backing is evidence,not regenerable scratch,and survives publication.
 a.raw_root.mkdir(parents=True,exist_ok=True);raw_backing=Path(mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve()))
 for name in ['copy-1','copy-2','jit-readback']:
  target=raw_backing/name;target.mkdir();(out/name).symlink_to(target,target_is_directory=True)
 for name in ['copy-1-output.tar.gz','copy-2-output.tar.gz','copy-1-serial.log.gz','copy-2-serial.log.gz','work.tar.gz']:(out/name).symlink_to(raw_backing/name)
 source_base=HERE.parent/'witnessed-fault-scale-20261021'
 plan=dict(raw_backing=str(raw_backing),prior_runs=[],selected_before_run_ns=time.time_ns(),sources={r['fixture']:r['source_run']for r in catalog},functions={r['fixture']:r['function']for r in catalog},counts=[0,1,1024,16384],workers=[8,16],max_workers=16,guest_cpus=8,clock='hpet',copies=2,blocks=48,replays=16,arms=['native','compiled-a','compiled-b','compiled-c'],controlled_names=27,orders='all24 arm orders twice; cyclic16-caller windows occur three times per population and arm; count/population,allocation,fork and arm orders reverse across copies; persistent workers pin caller modulo8; parent CPU0',cpu_clock='PERF_COUNT_SW_TASK_CLOCK',cpu_clock_scope='two passive per-process task-clock reads bracket each persistent worker invoke loop; process CPU includes test API,recipe,loop and counter-read overhead,excludes waiting before release; parent HPET wall includes accounting calls and coordination; nanosecond counter units;sampling disabled;parent sleep/busy diagnostics recorded',scope='predeclared all27 unchanged controlled witnessed bodies and native objects; 1024 versus16384 calls per request at fixed16-request bursts,zero/one controls; no selection by measured speed; each BPF caller/arm separately loaded; complete original controlled input recipes; 16 callers oversubscribe eight guest CPUs; HPET parent batch includes coordination,CPU accounting reads,recipe,loop and test API,checks afterward; no new function coverage or agent credit')
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 (out/'shared-clock-run.py.gz').write_bytes(gzip.compress(shared_path.read_bytes()))
 for name in ['run.py','report.py','control.cpp','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 for name in ['audit.py']:(out/('JIT-'+name+'.gz')).write_bytes(gzip.compress((source_base/name).read_bytes()))
 try:
  files={};readbacks=[];contexts={};images=set()
  for label,run in plan['sources'].items():
   run=Path(run);source=run/'untimed';contexts[label]=record(source/'context.json.gz');images.add(contexts[label]['image']);(out/(label+'-context.json.gz')).write_bytes((source/'context.json.gz').read_bytes());(w/(label+'.o')).write_bytes(gzip.decompress((source/'0.o.gz').read_bytes()));files[label+'.o']=w/(label+'.o');native=w/label;native.mkdir()
   restored=retained_work_members(source,{'native.o','native-source.o'})
   for name,data in restored.items():(native/name).write_bytes(data)
   (native/'paired-control.cpp').write_bytes(gzip.decompress((run/'paired/control.cpp.gz').read_bytes()));command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',native,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'control.cpp',native/'native.o',native/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/(label+'-control')],label+'-controller');files[label+'-control']=w/(label+'-control')
   readbacks.append(dict(fixture=label,function=plan['functions'][label],compiled_bytes_equal=(w/(label+'.o')).read_bytes()==gzip.decompress((source/'0.o.gz').read_bytes()),native_bytes_equal=all((native/n).read_bytes()==data for n,data in restored.items()),source=str(source),prior_native_host_checks=record(run/'state.json.gz').get('native_checked')if(run/'state.json.gz').exists()else None))
  if len(images)!=1:raise ValueError('fixture images differ; no same-guest comparison')
  packed(out/'input-readback.json.gz',readbacks);path=HERE.parent/'git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('concurrent_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  retry_used=False
  for copy in [1,2]:
   label='copy-'+str(copy);labels=list(plan['functions'])[::1 if copy==1 else-1];state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,w,Path(next(iter(images))),files,launch(copy,labels,a.clock),label,timeout=5400)
   for part in labels:
    if gzip.decompress((out/label/(part+'-control.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(label+'/'+part+' stopped at actual failure')
   print(label+' complete',flush=True)
  spec=importlib.util.spec_from_file_location('concurrent_audit',source_base/'audit.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out);state.update(phase='archiving')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  try:archive_work(out,w,raw_backing,state)
  except Exception as error:
   state.update(complete=False,error=str(error),phase='archive stopped');packed(out/'state.json.gz',state);(out/'archive-failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,str(HERE/'audit.py'),str(out)],cwd=ROOT,check=True)
if __name__=='__main__':main()
