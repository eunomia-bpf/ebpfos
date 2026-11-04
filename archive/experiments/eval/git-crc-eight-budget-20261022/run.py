#!/usr/bin/env python3
"""Price prior observed rollout overhead before retaining the same CRC candidate."""
import argparse,csv,gzip,importlib.util,io,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--prior-reuse-run',type=Path,default=ROOT/'results/wk-git-crc-long-reuse-20261022-01');p.add_argument('--copy-parallelism',type=int,choices=[1,2],default=2);p.add_argument('--fixtures',type=Path);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute();source=a.source_run.resolve();prior=a.prior_reuse_run.absolute();fixtures=(a.fixtures or Path(record(prior/'plan.json.gz')['fixtures'])).absolute()
 a.raw_root.mkdir(parents=True,exist_ok=True);backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve()));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(backing,target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=out/'work';w.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve())),target_is_directory=True)
 historical=record(prior/'plan.json.gz')['historical_charge_ns'];prior_prefix=record(prior/'clock.json.gz')['ns'];history=historical+prior_prefix;state=dict(complete=False,KVM_boots=0,phase='preparation',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 plan=dict(prior_interrupted_attempt='results/wk-git-crc-eight-budget-20261022-01',prior_interrupted_attempt_cost='unmeasured;excluded from current bounded net;no future credit;full agent net unmeasured',selected_before_run_ns=time.time_ns(),source_run=str(source),prior_reuse_run=str(prior),fixtures=str(fixtures),raw_backing=str(backing),cases=['uniform-large'],uniform_only=True,mix_slots=['uniform']*4,copies=2,blocks=32,future_jobs=16384,future_batches=2048,minimum_gain_percent=5,minimum_wins=24,prior_historical_charge_ns=historical,prior_measurement_execution_prefix_ns=prior_prefix,rollout_allowance_rule='maximum of the two prior observed rollout overheads for the same16,384-job horizon;estimated in C++ before decision;not an upper bound on new execution',callers=8,guest_vcpus=8,concurrent_copies=a.copy_parallelism,historical_charge_ns=history,scope=f'same16MiB pack,candidate and eight-caller controller as the prior eight-caller16,384-job study;episode parallelism={a.copy_parallelism}, selected after inconsistent concurrent keep decisions; prior unpriced eight-caller study ran sequentially;retained C++ rollout-priced fee estimator uses the maximum prior eight-caller rollout overhead;5percent/24of32 timing rule unchanged;no new candidate/compiler/source or unseen-input claim;rejected futures unobserved,not avoided-loss credit',reuse_scope='current preparation plus episode calibration/selection and future wall outside all timed batches;includes guest setup,loading,publication,checking,teardown;reference/native timed jobs reported separately',exclusions='partial historical ledger adds the prior eight-caller study recorded execution prefix once,including its sequential episodes and reference/native timed jobs;that prefix ends before final archival/report/audit;older candidate/input work remains in prior historical charge;other recent studies and new planning/harness/reporting/billing are not charged;bounded net is not full agent net',orders=f'same32 calibration blocks and six arm orders;allocation/fork order reverse by copy;reference/selected future pairs alternate;native audits each16th batch;episode parallelism={a.copy_parallelism};8-vCPU guests share16 host logical CPUs;copies are separate bounded episodes charging full shared preparation each,not additive savings')
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py','audit.py','select.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 try:
  for name in ['control.cpp','support.h']:
   data=gzip.decompress((prior/(name+'.gz')).read_bytes());(w/name).write_bytes(data);(out/(name+'.gz')).write_bytes(gzip.compress(data))
  (out/'prior-select.cpp.gz').write_bytes((prior/'select.cpp.gz').read_bytes());(w/'select.cpp').write_bytes((HERE/'select.cpp').read_bytes())
  for name in ['plan.json.gz','clock.json.gz','report.csv.gz']:(out/('prior-'+name)).write_bytes((prior/name).read_bytes())
  (w/'prior-report.csv').write_bytes(gzip.decompress((prior/'report.csv.gz').read_bytes()))
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};restored=retained_work_members(source,names)
  for name,data in restored.items():(w/name).write_bytes(data)
  (out/'source-context.json.gz').write_bytes((source/'context.json.gz').read_bytes())
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
  for directory in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:directory.mkdir(parents=True)
  for name in ['manager.h','bound.h','fixture.h']:(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
  for name in ['load.h','link.h']:(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
  (out/'pack-fixtures.json.gz').write_bytes((fixtures/'pack-fixtures.json.gz').read_bytes());wanted={f'work/uniform{suffix}'for suffix in ['.pack','.expected.idx','.expected.hash']};found=set()
  with tarfile.open(fixtures/'work.tar.gz','r|gz')as archive:
   for member in archive:
    if member.name in wanted:(w/Path(member.name).name).write_bytes(archive.extractfile(member).read());found.add(member.name)
  if found!=wanted:raise FileNotFoundError('retained fixture members missing')
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];lib=IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,w/'control.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'control'],'controller');command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror',w/'select.cpp','-o',w/'select'],'selector')
  packed(out/'input-readback.json.gz',dict(source_run=str(source),all_byte_equal=all((w/n).read_bytes()==data for n,data in restored.items()),files=sorted(restored)))
  path=HERE.parent/'git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('long_reuse_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));preparation=time.monotonic_ns()-started;packed(out/'preparation.json.gz',dict(ns=preparation,current_authoring_build_prefix_ns=0,scope='restore retained inputs and compile frozen controller/selector;new planning/harness creation excluded'))
  files={n:w/n for n in names};files.update(control=w/'control',git=Path('/usr/bin/git'));files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  selected=dict(files,**{'uniform'+suffix:w/('uniform'+suffix)for suffix in ['.pack','.expected.idx','.expected.hash']})
  import threading
  attempts_lock=threading.Lock()
  def attempt(label):
   with attempts_lock:
    state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);packed(out/(label+'-attempt.json.gz'),dict(started_ns=time.time_ns()))
  def run_episode(copy):
   case='uniform-large';episode=out/(case+'-'+str(copy));episode.mkdir();cal=case+'-calibration-'+str(copy);attempt(cal);before=time.monotonic_ns()
   transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',selected,f'/control calibration {copy} 0 32 > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',cal,timeout=1800);calibration_wall=time.monotonic_ns()-before
   if gzip.decompress((out/cal/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(cal+' failed')
   input_csv=episode/'calibration.csv';input_csv.write_bytes(gzip.decompress((out/cal/'batches.csv.gz').read_bytes()));before=time.monotonic_ns();decision_bytes=command(out,[w/'select',input_csv,str(preparation+calibration_wall),str(history),str(plan['future_jobs']),w/'prior-report.csv'],case+'-select-'+str(copy));decision_wall=time.monotonic_ns()-before;input_csv.unlink();(episode/'decision.csv.gz').write_bytes(gzip.compress(decision_bytes));decision=next(csv.DictReader(io.StringIO(decision_bytes.decode())));keep=int(decision['keep_reuse']);future=case+'-future-'+str(copy)
   if not keep:
    packed(episode/'costs.json.gz',dict(shared_preparation_ns=preparation,calibration_wall_ns=calibration_wall,decision_wall_ns=decision_wall,qualification_actual_ns=preparation+calibration_wall+decision_wall,future_wall_ns=0,future_skipped=True,reason='fixed selector rejects;no future work or credit'));print('copy'+str(copy)+' rejected; no future guest',flush=True);return
   attempt(future);before=time.monotonic_ns();batch_count=plan['future_batches']
   transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',selected,f'/control future {copy} {keep} {batch_count} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',future,timeout=3600);future_wall=time.monotonic_ns()-before
   packed(episode/'costs.json.gz',dict(shared_preparation_ns=preparation,calibration_wall_ns=calibration_wall,decision_wall_ns=decision_wall,qualification_actual_ns=preparation+calibration_wall+decision_wall,future_wall_ns=future_wall))
   if gzip.decompress((out/future/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(future+' failed')
   print('copy'+str(copy)+' reuse='+str(keep)+' history='+decision['keep_history'],flush=True)
  with ThreadPoolExecutor(max_workers=a.copy_parallelism)as pool:
   futures=[pool.submit(run_episode,copy)for copy in [1,2]];errors=[]
   for future in futures:
    try:future.result()
    except Exception as error:errors.append(str(error))
  if errors:raise RuntimeError('; '.join(errors))
  state.update(phase='archiving')
 except Exception as error:
  state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  state['complete']=False;packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started))
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
