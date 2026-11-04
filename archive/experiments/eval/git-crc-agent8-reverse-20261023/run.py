#!/usr/bin/env python3
"""Opposite-order repeat of the eight-block qualification policy at32 callers with the same retained CRC candidate."""
import argparse,csv,gzip,importlib.util,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--previous-pair',type=Path,default=ROOT/'results/wk-git-crc-agent8-20261023-01');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--prior-priced-run',type=Path,default=ROOT/'results/wk-git-crc-eight-budget-20261022-03');p.add_argument('--prior-rollout-run',type=Path,default=ROOT/'results/wk-git-crc-long-reuse-20261022-01');p.add_argument('--heldout-run',type=Path,default=ROOT/'results/wk-git-crc-live-heldout-20261022-01');p.add_argument('--native-reference-run',type=Path,default=ROOT/'results/wk-git-crc-full-native-20261023-01');p.add_argument('--previous-policy-run',type=Path,default=ROOT/'results/wk-git-crc-agent16-20261023-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));a=p.parse_args();start=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True)
 plan=dict(previous_pair=str(a.previous_pair.resolve()),previous_policy_run=str(a.previous_policy_run.resolve()),source_run=str(a.source_run.resolve()),prior_priced_run=str(a.prior_priced_run.resolve()),prior_rollout_run=str(a.prior_rollout_run.resolve()),heldout_run=str(a.heldout_run.resolve()),selected_before_run_ns=time.time_ns(),future_jobs=16384,batch_jobs=32,blocks=8,copies=1,callers=32,guest_cpus=8,mode_order=['control','agent'],copy=2,scope='second sequential pair with opposite guest order and reversed owner allocation,worker launch and calibration arm order;not isolated order or policy effects;old heldout inputs reused,not unseen;new8-block5percent6-win selector,retained eight-caller rollout allowance without refit;repeated native pricing jobs removed,all compiled outputs still checked against retained native-generated index/hash;actual fee forecast compared with completed costs;no new candidate or idiom change;native cost measured separately,not a new full-mode native baseline')
 packed(out/'plan.json.gz',plan);state=dict(complete=False,KVM_boots=0,phase='preparation');packed(out/'state.json.gz',state)
 for n in ['run.py','control.cpp','select.cpp','supervise.py']:(out/(n+'.gz')).write_bytes(gzip.compress((HERE/n).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));packed(out/(label+'.json.gz'),dict(argv=list(map(str,argv)),returncode=q.returncode,elapsed_ns=time.monotonic_ns()-before));q.check_returncode()
 try:
  (out/'previous-pair-report.csv.gz').write_bytes((a.previous_pair/'report.csv.gz').read_bytes())
  native=a.native_reference_run;dest=out/'native-reference';dest.mkdir()
  names=['report.csv.gz','preparation.json.gz','supervisor-exit.json.gz','initial-readback-clock.json.gz','plan.json.gz']+[x+'-elapsed.json.gz'for x in ['copy-1-native-original','copy-1-native-candidate','copy-2-native-candidate','copy-2-native-original']]
  for n in names:(dest/n).write_bytes((native/n).read_bytes())
  packed(out/'native-reference-plan.json.gz',dict(source=str(native.resolve()),selected_before_current_guest_outcome_ns=time.time_ns(),scope='four earlier native-only futures;descriptive full-cost reference,not interleaved controls or a causal compiler effect;no new native execution'))
  for n in ['control.cpp','select.cpp']:(out/('previous-policy-'+n+'.gz')).write_bytes((a.previous_policy_run/(n+'.gz')).read_bytes())
  data=retained_work_members(a.source_run,{'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'})
  for n,v in data.items():(w/n).write_bytes(v)
  (out/'source-context.json.gz').write_bytes((a.source_run/'context.json.gz').read_bytes());(w/'support.h').write_bytes(gzip.decompress((a.prior_priced_run/'support.h.gz').read_bytes()));(out/'support.h.gz').write_bytes((a.prior_priced_run/'support.h.gz').read_bytes())
  for n in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/n).write_bytes(gzip.decompress((a.source_run/(n+'.gz')).read_bytes()))
  for folder,names in [('archive/experiments/rt-component-runtime/sha-init',['manager.h','bound.h','fixture.h']),('runtime/link/compiled',['load.h','link.h'])]:
   d=w/folder;d.mkdir(parents=True)
   for n in names:(d/n).write_bytes((w/n).read_bytes())
  inputs=retained_work_members(a.heldout_run,{label+s for label in ['calibration','heldout']for s in ['.pack','.expected.idx','.expected.hash']})
  for n,v in inputs.items():(w/n).write_bytes(v)
  for n in ['fixtures.json.gz','fixture-disjointness.json.gz']:(out/n).write_bytes((a.heldout_run/n).read_bytes())
  includes=['-I',w,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];command('controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',IMAGE.parents[3]/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control']);common=time.monotonic_ns()-start;before=time.monotonic_ns();(w/'select.cpp').write_bytes((HERE/'select.cpp').read_bytes());(out/'select.cpp.gz').write_bytes(gzip.compress((HERE/'select.cpp').read_bytes()));(out/'previous-select.cpp.gz').write_bytes((a.prior_priced_run/'select.cpp.gz').read_bytes());command('selector',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',w/'select.cpp','-o',w/'select']);(out/'prior-rollout-report.csv.gz').write_bytes((a.prior_rollout_run/'report.csv.gz').read_bytes());(w/'prior-report.csv').write_bytes(gzip.decompress((a.prior_rollout_run/'report.csv.gz').read_bytes()));extra=time.monotonic_ns()-before;packed(out/'preparation.json.gz',dict(shared_ns=common,agent_extra_ns=extra));history=record(a.prior_priced_run/'plan.json.gz')['historical_charge_ns']+record(a.prior_priced_run/'clock.json.gz')['ns'];packed(out/'historical-charge.json.gz',dict(ns=history,scope='retained earlier priced prefix only;not complete history'))
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('agent32_guest',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={n:w/n for n in data};files.update(control=w/'control',select=w/'select');files['prior-report.csv']=w/'prior-report.csv';files.update({n:w/n for n in inputs});files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for n in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[n]=Path('/lib/x86_64-linux-gnu',n).resolve()
  modes=plan['mode_order']
  for mode in modes:
   label='copy-1-'+mode;state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);before=time.monotonic_ns();transport.guest(out,w,IMAGE,files,f'/control {mode} 2 0 512 heldout {common+extra} {history} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800);packed(out/(label+'-elapsed.json.gz'),dict(ns=time.monotonic_ns()-before))
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed;actual raw retained')
   print(label+' complete',flush=True)
  state.update(phase='archiving')
 except Exception as e:state.update(phase='stopped',error=str(e));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(e),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-start));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
if __name__=='__main__':main()
