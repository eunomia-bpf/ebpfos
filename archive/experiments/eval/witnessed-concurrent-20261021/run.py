#!/usr/bin/env python3
"""Measure the existing22 witnessed recipes with one,two and four private callers."""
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
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--catalog',type=Path,help='CSV fixture,function,source_run for an existing controlled subset');p.add_argument('--controlled-names',type=int,default=22);p.add_argument('--catalog-run',type=Path,default=ROOT/'results/wk-witnessed-tsc-cohort-20261021-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--clock',choices=['hpet','tsc'],default='hpet');a=p.parse_args();out=a.out.resolve();out.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);w=Path(mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve()));(out/'work').symlink_to(w,target_is_directory=True);started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='restore');packed(out/'state.json.gz',state)
 catalog_data=a.catalog.read_bytes()if a.catalog else gzip.decompress((a.catalog_run/'catalog.csv.gz').read_bytes())
 catalog=list(csv.DictReader(io.StringIO(catalog_data.decode())))
 if not catalog or len({r['fixture']for r in catalog})!=len(catalog):raise ValueError('empty or duplicate fixture catalog')
 if not a.catalog and len(catalog)!=22:raise ValueError('expected the complete existing22-function controlled cohort')
 (out/'catalog.csv.gz').write_bytes(gzip.compress(catalog_data))
 plan=dict(prior_runs=[str(r.resolve())for r in a.prior_run],selected_before_run_ns=time.time_ns(),sources={r['fixture']:r['source_run']for r in catalog},functions={r['fixture']:r['function']for r in catalog},counts=[0,1,1024],workers=[1,2,4],clock=a.clock,copies=2,blocks=48,replays=128,arms=['native','compiled-a','compiled-b','compiled-c'],orders='all24 arm orders twice; each singleton CPU and pair subset equally represented; cohort,count,allocation,base arm and function orders reverse across copies; persistent forked workers pinned0..3, private native address spaces and private BPF object per worker/compiled arm; parent CPU0',scope='same22 compiled/native bodies; HPET controller timestamps parent batches only; optional eligible TSC also records worker elapsed; parent batch makespan includes process wake/completion; input recipes,loop/hash and test API remain included; output checks after clocks; no new function coverage or agent credit')
 if a.catalog:plan.update(controlled_names=a.controlled_names,scope=f'existing{len(catalog)} private fixtures; matched native and stock test API requests; parent batch includes coordination,recipes,loop/hash and clock brackets; no shared-object contention or agent credit')
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 (out/'shared-clock-run.py.gz').write_bytes(gzip.compress(shared_path.read_bytes()))
 for name in ['run.py','report.py','control.cpp','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 try:
  files={};readbacks=[];contexts={};images=set()
  for label,run in plan['sources'].items():
   run=Path(run);source=run/'untimed';contexts[label]=record(source/'context.json.gz');images.add(contexts[label]['image']);(out/(label+'-context.json.gz')).write_bytes((source/'context.json.gz').read_bytes());(w/(label+'.o')).write_bytes(gzip.decompress((source/'0.o.gz').read_bytes()));files[label+'.o']=w/(label+'.o');native=w/label;native.mkdir()
   restored=retained_work_members(source,{'native.o','native-source.o'})
   for name,data in restored.items():(native/name).write_bytes(data)
   (native/'paired-control.cpp').write_bytes(gzip.decompress((run/'paired/control.cpp.gz').read_bytes()));command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',native,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'control.cpp',native/'native.o',native/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/(label+'-control')],label+'-controller');files[label+'-control']=w/(label+'-control')
   readbacks.append(dict(fixture=label,function=plan['functions'][label],compiled_bytes_equal=(w/(label+'.o')).read_bytes()==gzip.decompress((source/'0.o.gz').read_bytes()),native_bytes_equal=all((native/n).read_bytes()==data for n,data in restored.items()),source=str(source),prior_native_host_checks=record(run/'state.json.gz').get('native_checked')if(run/'state.json.gz').exists()else None))
  if len(images)!=1:raise ValueError('fixture images differ; no same-guest comparison')
  packed(out/'input-readback.json.gz',readbacks);path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('concurrent_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  retry_used=False
  for copy in [1,2]:
   label='copy-'+str(copy);labels=list(plan['functions'])[::1 if copy==1 else-1];state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,w,Path(next(iter(images))),files,launch(copy,labels,a.clock),label,timeout=1800)
   if a.clock=='tsc'and not retry_used and refused_clock(out,label,labels):label=retry_clock_guest(out,w,copy,labels,a.clock,Path(next(iter(images))),files,transport,state);retry_used=True
   for part in labels:
    if gzip.decompress((out/label/(part+'-control.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(label+'/'+part+' stopped at actual failure')
   print(label+' complete',flush=True)
  spec=importlib.util.spec_from_file_location('concurrent_audit',HERE/'audit.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out);state.update(complete=True,phase='complete')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  with tarfile.open(out/'work.tar.gz','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
