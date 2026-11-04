#!/usr/bin/env python3
"""Reuse complete witnessed fixtures to measure request amortization against native."""
import argparse,csv,gzip,importlib.util,json,os,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members,CANONICAL
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def launch(copy,labels,clock):
 # Stop after the first refusal rather than repeating a thirty-second clock
 # wait for every remaining fixture in a guest that cannot offer that clock.
 names=' '.join(labels)
 return f'''for wk_fixture in {names}; do
/$wk_fixture-control {copy} $wk_fixture {clock} > /output/$wk_fixture-stdout 2> /output/$wk_fixture-stderr
wk_fixture_rc=$?
echo $wk_fixture_rc > /output/$wk_fixture-control.rc
echo WK_FIXTURE_DONE $wk_fixture $wk_fixture_rc
if [ "$wk_fixture_rc" -ne 0 ]; then break; fi
done'''
def refused_clock(out,label,labels):
 present=[part for part in labels if(out/label/(part+'-control.rc.gz')).exists()]
 return bool(present)and all(gzip.decompress((out/label/(part+'-control.rc.gz')).read_bytes()).strip()==b'4'for part in present)
def retry_clock_guest(out,w,copy,labels,clock,image,files,transport,state):
 original=f'copy-{copy}';label=original+'-clock-retry';journal=record(out/'clock-refusals.json.gz')if(out/'clock-refusals.json.gz').exists()else[]
 journal.append(dict(copy=copy,source=original,stage='clock selection',message='requested TSC unavailable; no programs admitted',replacement=label,selected_before_retry_ns=time.time_ns()))
 packed(out/'clock-refusals.json.gz',journal);overrides=record(out/'copy-overrides.json.gz')if(out/'copy-overrides.json.gz').exists()else{};overrides[str(copy)]=label;packed(out/'copy-overrides.json.gz',overrides);state.update(complete=False,phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state)
 transport.guest(out,w,image,files,launch(copy,labels,clock),label,timeout=1800)
 return label
def audit_completed_copies(out):
 # A later refusal does not erase evidence or change its incomplete state.
 if not any(gzip.decompress(path.read_bytes()).strip()==b'0'for path in out.glob('copy-*/*-control.rc.gz')):return False
 spec=importlib.util.spec_from_file_location('partial_request_scale_audit',HERE/'audit.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out)
 packed(out/'partial-source-readback.json.gz',dict(before_work_archive=True,new_KVM_boots=0,scope='successful copies only; original failure and incomplete state retained'))
 return True
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--normal-run',type=Path,default=ROOT/'results/wk-witnessed-normalized-time-20261021-01');p.add_argument('--sched-run',type=Path,default=ROOT/'results/wk-witnessed-sched-graph-20261021-02');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--catalog',type=Path,help='CSV fixture,function,source_run; each source contains untimed and paired artifacts');p.add_argument('--clock',choices=['hpet','tsc'],default='hpet');p.add_argument('--controlled-names',type=int,default=22);p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);w=Path(mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve()));(out/'work').symlink_to(w,target_is_directory=True);started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='restore');packed(out/'state.json.gz',state)
 plan=dict(selected_before_run_ns=time.time_ns(),sources=dict(normal=str(a.normal_run.resolve()),sched=str(a.sched_run.resolve())),functions=dict(normal='set_normalized_timespec64',sched='vruntime_eligible'),counts=[0,1,16,64,256,1024,4096,16384],clock=a.clock,copies=2,blocks=48,replays=16,arms=['native','compiled-a','compiled-b','compiled-c'],orders='all24 arm permutations twice; rotate after each request; reverse allocation,permutation and fixture order in copy2; alternate count direction by block',scope='reuse exact compiled caller/source bytes and native objects; three independently admitted copies per fixture; full request wall includes native invocation or stock BPF test API; differential complete output hashes; input recipe/loop/hash remain included; no new function coverage,agent decision or source/pass/verifier changes');
 if a.catalog:
  catalog=list(csv.DictReader(a.catalog.open()));plan.update(sources={r['fixture']:r['source_run']for r in catalog},functions={r['fixture']:r['function']for r in catalog});(out/'catalog.csv.gz').write_bytes(gzip.compress(a.catalog.read_bytes()))
 if a.controlled_names!=22:plan['controlled_names']=a.controlled_names
 packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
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
  packed(out/'input-readback.json.gz',readbacks);path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('request_scale_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  retry_used=False
  for copy in [1,2]:
   label='copy-'+str(copy);labels=list(plan['functions'])[::1 if copy==1 else-1];state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,w,Path(next(iter(images))),files,launch(copy,labels,a.clock),label,timeout=1800)
   if a.clock=='tsc'and not retry_used and refused_clock(out,label,labels):label=retry_clock_guest(out,w,copy,labels,a.clock,Path(next(iter(images))),files,transport,state);retry_used=True
   for part in labels:
    if gzip.decompress((out/label/(part+'-control.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(label+'/'+part+' stopped at actual failure')
   print(label+' complete',flush=True)
  spec=importlib.util.spec_from_file_location('request_scale_audit',HERE/'audit.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.audit(out);state.update(complete=True,phase='complete')
 except Exception as error:
  state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
  try:audit_completed_copies(out)
  except Exception as readback_error:
   state['source_readback_error']=str(readback_error);(out/'source-readback-failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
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
