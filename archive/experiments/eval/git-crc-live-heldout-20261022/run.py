#!/usr/bin/env python3
"""Qualify on retained uniform objects, then select and run disjoint objects in KVM."""
import argparse,csv,gzip,hashlib,importlib.util,json,os,random,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--prior-priced-run',type=Path,default=ROOT/'results/wk-git-crc-eight-budget-20261022-03');p.add_argument('--prior-rollout-run',type=Path,default=ROOT/'results/wk-git-crc-long-reuse-20261022-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-large-eight-20261022-01/fixtures');p.add_argument('--prior-agent-run',type=Path,default=ROOT/'results/wk-git-crc-live-agent-20261022-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True);state=dict(complete=False,KVM_boots=0,phase='preparation',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 plan=dict(source_run=str(a.source_run.absolute()),prior_priced_run=str(a.prior_priced_run.absolute()),prior_rollout_run=str(a.prior_rollout_run.absolute()),fixtures=str(a.fixtures.absolute()),prior_controller_source='results/wk-git-crc-live-agent-20261022-01',prior_agent_run=str(a.prior_agent_run.absolute()),heldout_seed=0x574B484F4C444F55,selected_before_run_ns=time.time_ns(),future_jobs=16384,batch_jobs=8,blocks=32,copies=2,callers=8,guest_cpus=8,image=str(IMAGE),concurrent_copies=1,mode_orders=[['control','agent','native'],['native','agent','control']],scope='retained CRC candidate and byte-identical C++ selector source;qualification,decision,publication and production in one guest;selected jobs always use the exercised base owner,publication between batches with no active Git children;qualification on retained16MiB uniform pack;production on preselected disjoint32-object16MiB uniform pack;bounded same-distribution input transfer only;decision fee includes measured host preparation and local controller qualification plus prior observed rollout allowance,not pre-main guest boot;full mode cost includes all guest boot,selection,checking,transport and teardown and entire global remainder;shared preparation once per standalone mode,not additive;partial history and new planning/harness/reporting/billing excluded from full net;native original-source CRC algorithm differs from candidate')
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py','audit.py','control.cpp','supervise.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  begin=time.monotonic_ns();r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,elapsed_ns=time.monotonic_ns()-begin,argv=list(map(str,argv))));r.check_returncode();return r
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};data=retained_work_members(a.source_run,names)
  for name,value in data.items():(w/name).write_bytes(value)
  (out/'source-context.json.gz').write_bytes((a.source_run/'context.json.gz').read_bytes());(w/'support.h').write_bytes(gzip.decompress((a.prior_priced_run/'support.h.gz').read_bytes()));(out/'support.h.gz').write_bytes((a.prior_priced_run/'support.h.gz').read_bytes());(out/'prior-control.cpp.gz').write_bytes((ROOT/plan['prior_controller_source']/'control.cpp.gz').read_bytes());(w/'control.cpp').write_bytes((HERE/'control.cpp').read_bytes())
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((a.source_run/(name+'.gz')).read_bytes()))
  for folder,parts in [('archive/experiments/rt-component-runtime/sha-init',['manager.h','bound.h','fixture.h']),('runtime/link/compiled',['load.h','link.h'])]:
   dest=w/folder;dest.mkdir(parents=True)
   for name in parts:(dest/name).write_bytes((w/name).read_bytes())
  metadata=record(a.fixtures/'pack-fixtures.json.gz')['uniform'];selected=retained_work_members(a.fixtures,{'uniform.pack','uniform.expected.idx','uniform.expected.hash'})
  for suffix in ['.pack','.expected.idx','.expected.hash']:(w/('calibration'+suffix)).write_bytes(selected['uniform'+suffix])
  repo=w/'heldout.git';environment=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
  def git(label,argv,data=None):
   begin=time.monotonic_ns();result=subprocess.run(list(map(str,argv)),input=data,capture_output=True,cwd=w,env=environment);(out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));packed(out/(label+'.json.gz'),dict(argv=list(map(str,argv)),returncode=result.returncode,elapsed_ns=time.monotonic_ns()-begin));result.check_returncode();return result.stdout
  git('fixture-init',['git','init','--bare',repo]);random_source=random.Random(plan['heldout_seed']);objects=[]
  for index in range(32):objects.append(git('fixture-object-'+str(index),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],random_source.randbytes(524288)).strip())
  payload=git('fixture-pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--window=0','--depth=0','--threads=1'],b'\n'.join(objects)+b'\n');(w/'heldout.pack').write_bytes(payload)
  expected=git('fixture-index',['git','index-pack','-o',w/'heldout.expected.idx',w/'heldout.pack']).strip();(w/'heldout.expected.hash').write_bytes(expected)
  calibration_ids=set(git('calibration-objects',['git','show-index'],selected['uniform.expected.idx']).splitlines());heldout_ids=set(git('heldout-objects',['git','show-index'],(w/'heldout.expected.idx').read_bytes()).splitlines())
  calibration_hashes={x.split()[1].decode()for x in calibration_ids};heldout_hashes={x.split()[1].decode()for x in heldout_ids};assert len(calibration_hashes)==len(heldout_hashes)==32 and not calibration_hashes&heldout_hashes
  heldout=dict(seed=plan['heldout_seed'],requested_objects=32,distinct_objects=32,source_bytes=16777216,pack_bytes=len(payload),index_bytes=(w/'heldout.expected.idx').stat().st_size,expected_hash=expected.decode())
  packed(out/'fixtures.json.gz',dict(calibration=metadata,heldout=heldout));packed(out/'fixture-disjointness.json.gz',dict(calibration_object_ids=sorted(calibration_hashes),heldout_object_ids=sorted(heldout_hashes),intersection_count=0,seed_selected_before_measurement=True))
  packed(out/'input-readback.json.gz',dict(files=sorted(data),all_byte_equal=all((w/n).read_bytes()==v for n,v in data.items()),calibration_fixture_byte_equal=True,heldout_fixture_new=True))
  includes=['-I',w,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];command('controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,w/'control.cpp',IMAGE.parents[3]/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control']);common=time.monotonic_ns()-started
  begin=time.monotonic_ns();(w/'select.cpp').write_bytes(gzip.decompress((a.prior_priced_run/'select.cpp.gz').read_bytes()));(out/'select.cpp.gz').write_bytes((a.prior_priced_run/'select.cpp.gz').read_bytes());command('selector',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',w/'select.cpp','-o',w/'select']);(out/'prior-rollout-report.csv.gz').write_bytes((a.prior_rollout_run/'report.csv.gz').read_bytes());(w/'prior-report.csv').write_bytes(gzip.decompress((a.prior_rollout_run/'report.csv.gz').read_bytes()));agent_extra=time.monotonic_ns()-begin;packed(out/'preparation.json.gz',dict(shared_ns=common,agent_extra_ns=agent_extra));history=record(a.prior_priced_run/'plan.json.gz')['historical_charge_ns']+record(a.prior_priced_run/'clock.json.gz')['ns']+record(a.prior_agent_run/'clock.json.gz')['ns'];plan['partial_historical_charge_ns']=history;packed(out/'plan.json.gz',plan)
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('live_agent_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={name:w/name for name in data};files.update(control=w/'control',select=w/'select');files['prior-report.csv']=w/'prior-report.csv';files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  for label in ['calibration','heldout']:
   for suffix in ['.pack','.expected.idx','.expected.hash']:files[label+suffix]=w/(label+suffix)
  for copy,order in enumerate(plan['mode_orders'],1):
   costs={}
   for mode in order:
    label=f'copy-{copy}-{mode}';state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);begin=time.monotonic_ns();transport.guest(out,w,IMAGE,files,f'/control {mode} {copy} 0 2048 heldout {common+agent_extra} {history} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800);elapsed=time.monotonic_ns()-begin;packed(out/(label+'-elapsed.json.gz'),dict(ns=elapsed));costs[mode+'_guest_ns']=elapsed
    if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed;actual raw retained')
    if mode=='agent':(out/f'decision-{copy}.csv.gz').write_bytes((out/label/'decision.csv.gz').read_bytes());costs['keep']=int(next(csv.DictReader(gzip.open(out/label/'decision.csv.gz','rt')))['keep_reuse'])
    print(label+' complete',flush=True)
   costs.update(shared_preparation_ns=common,agent_extra_preparation_ns=agent_extra,baseline_total_ns=common+costs['control_guest_ns'],native_total_ns=common+costs['native_guest_ns'],agent_total_ns=common+agent_extra+costs['agent_guest_ns']);packed(out/f'costs-{copy}.json.gz',costs)
  state.update(phase='archiving')
 except Exception as error:state.update(phase='stopped',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest')and entry.name!='heldout.git':archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if state['complete']:subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
if __name__=='__main__':main()
