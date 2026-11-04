#!/usr/bin/env python3
"""Compare complete agent, unchanged and native modes on a held-out source pack."""
import argparse,gzip,importlib.util,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members,CANONICAL
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--prior-priced-run',type=Path,default=ROOT/'results/wk-git-crc-eight-budget-20261022-03');p.add_argument('--prior-rollout-run',type=Path,default=ROOT/'results/wk-git-crc-long-reuse-20261022-01');p.add_argument('--calibration-fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--heldout-fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-heldout-20261021-01/fixtures');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True);state=dict(complete=False,KVM_boots=0,phase='preparation',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 plan=dict(source_run=str(a.source_run.absolute()),prior_priced_run=str(a.prior_priced_run.absolute()),prior_rollout_run=str(a.prior_rollout_run.absolute()),calibration_fixtures=str(a.calibration_fixtures.absolute()),heldout_fixtures=str(a.heldout_fixtures.absolute()),selected_before_run_ns=time.time_ns(),future_jobs=16384,batch_jobs=8,blocks=32,copies=2,callers=8,guest_cpus=8,image=str(IMAGE),concurrent_copies=1,mode_orders=[['control','agent','native'],['native','agent','control']],scope='same retained four-byte CRC proposal and exact C++ two-control selector;calibrate on source files0..31,run chosen/fallback body on source files32..63;source packs fixed before timing;unchanged and native complete-mode controls;production modes contain no interleaved diagnostic jobs;qualification/oracles/selector/second guest charged to agent;shared preparation charged once per standalone mode,standalone modes not additive;host transport,checking,setup and teardown remain inside elapsed guest intervals;new planning/harness/reporting/billing and partial overlapping history excluded from bounded mode comparison;no full agent net or kernel overhead claim')
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py','audit.py','control.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,elapsed_ns=time.monotonic_ns()-before,argv=list(map(str,argv))));r.check_returncode();return r
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};data=retained_work_members(a.source_run,names)
  for name,value in data.items():(w/name).write_bytes(value)
  (out/'source-context.json.gz').write_bytes((a.source_run/'context.json.gz').read_bytes());(w/'support.h').write_bytes(gzip.decompress((a.prior_priced_run/'support.h.gz').read_bytes()));(out/'support.h.gz').write_bytes((a.prior_priced_run/'support.h.gz').read_bytes());(out/'prior-control.cpp.gz').write_bytes((a.prior_priced_run/'control.cpp.gz').read_bytes());(w/'control.cpp').write_bytes((HERE/'control.cpp').read_bytes())
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((a.source_run/(name+'.gz')).read_bytes()))
  for folder,names_in in [('archive/experiments/rt-component-runtime/sha-init',['manager.h','bound.h','fixture.h']),('runtime/link/compiled',['load.h','link.h'])]:
   dest=w/folder;dest.mkdir(parents=True)
   for name in names_in:(dest/name).write_bytes((w/name).read_bytes())
  fixtures={}
  for label,source in [('calibration',a.calibration_fixtures),('heldout',a.heldout_fixtures)]:
   selected=retained_work_members(source,{'source/input.pack','source/expected.idx','source/expected.hash'});mapping={'source/input.pack':label+'.pack','source/expected.idx':label+'.expected.idx','source/expected.hash':label+'.expected.hash'}
   for name,value in selected.items():(w/mapping[name]).write_bytes(value)
   for name in ['fixture-source.json.gz','source-files.json.gz']:(out/(label+'-'+name)).write_bytes((source/name).read_bytes())
   fixtures[label]=record(source/'fixture-source.json.gz')
  first={r['path']for r in record(a.calibration_fixtures/'source-files.json.gz')};second={r['path']for r in record(a.heldout_fixtures/'source-files.json.gz')};assert len(first)==len(second)==32 and not first&second and fixtures['calibration']['expected_hash']!=fixtures['heldout']['expected_hash'];packed(out/'fixtures.json.gz',fixtures);packed(out/'input-readback.json.gz',dict(files=sorted(data),all_byte_equal=all((w/n).read_bytes()==v for n,v in data.items()),disjoint_source_files=64,calibration_pack_bytes=fixtures['calibration']['pack_bytes'],heldout_pack_bytes=fixtures['heldout']['pack_bytes']))
  includes=['-I',w,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];command('controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,w/'control.cpp',IMAGE.parents[3]/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control']);common=time.monotonic_ns()-started
  before=time.monotonic_ns();(w/'select.cpp').write_bytes(gzip.decompress((a.prior_priced_run/'select.cpp.gz').read_bytes()));(out/'select.cpp.gz').write_bytes((a.prior_priced_run/'select.cpp.gz').read_bytes());command('selector',['clang++-18','-O2','-Wall','-Wextra','-Werror',w/'select.cpp','-o',w/'select']);(out/'prior-rollout-report.csv.gz').write_bytes((a.prior_rollout_run/'report.csv.gz').read_bytes());(w/'prior-report.csv').write_bytes(gzip.decompress((a.prior_rollout_run/'report.csv.gz').read_bytes()));agent_extra=time.monotonic_ns()-before;packed(out/'preparation.json.gz',dict(shared_ns=common,agent_extra_ns=agent_extra,scope='recorded input restoration/controller build shared per standalone mode;selector build charged only to agent;new planning/harness authoring excluded'))
  history=record(a.prior_priced_run/'plan.json.gz')['historical_charge_ns']+record(a.prior_priced_run/'clock.json.gz')['ns'];plan['partial_historical_charge_ns']=history;packed(out/'plan.json.gz',plan)
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('source_deployment_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={name:w/name for name in data};files.update(control=w/'control',git=Path('/usr/bin/git'));files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  for label in ['calibration','heldout']:
   for suffix in ['.pack','.expected.idx','.expected.hash']:files[label+suffix]=w/(label+suffix)
  def guest(copy,mode,keep=0):
   label=f'copy-{copy}-{mode}';state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);before=time.monotonic_ns();fixture='calibration'if mode=='calibration'else'heldout';count=32 if mode=='calibration'else 2048;transport.guest(out,w,IMAGE,files,f'/control {mode} {copy} {keep} {count} {fixture} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800);elapsed=time.monotonic_ns()-before;packed(out/(label+'-elapsed.json.gz'),dict(ns=elapsed))
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed;actual raw retained')
   print(label+' complete',flush=True);return elapsed
  for copy,order in enumerate(plan['mode_orders'],1):
   costs={}
   for mode in order:
    if mode!='agent':costs[mode+'_guest_ns']=guest(copy,mode);continue
    costs['calibration_guest_ns']=guest(copy,'calibration');input_csv=w/'calibration.csv';input_csv.write_bytes(gzip.decompress((out/f'copy-{copy}-calibration/batches.csv.gz').read_bytes()));before=time.monotonic_ns();result=command('decision-'+str(copy),[w/'select',input_csv,str(common+agent_extra+costs['calibration_guest_ns']),str(history),'16384',w/'prior-report.csv']);costs['selection_wall_ns']=time.monotonic_ns()-before;(out/f'decision-{copy}.csv.gz').write_bytes(gzip.compress(result.stdout));import csv,io;d=next(csv.DictReader(io.StringIO(result.stdout.decode())));costs['keep']=int(d['keep_reuse']);costs['deployment_guest_ns']=guest(copy,'deploy',costs['keep'])
   costs.update(shared_preparation_ns=common,agent_extra_preparation_ns=agent_extra,baseline_total_ns=common+costs['control_guest_ns'],native_total_ns=common+costs['native_guest_ns'],agent_total_ns=common+agent_extra+costs['calibration_guest_ns']+costs['selection_wall_ns']+costs['deployment_guest_ns']);packed(out/f'costs-{copy}.json.gz',costs)
  state.update(phase='archiving')
 except Exception as e:state.update(phase='stopped',error=str(e));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(e),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if state['complete']:subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
