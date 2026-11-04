#!/usr/bin/env python3
"""Run the fixed eight-block CRC agent on freshly generated disjoint production objects."""
import argparse,csv,gzip,importlib.util,json,os,random,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--previous-pair',type=Path,default=ROOT/'results/wk-git-crc-agent8-reverse-20261023-01');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--prior-priced-run',type=Path,default=ROOT/'results/wk-git-crc-eight-budget-20261022-03');p.add_argument('--prior-rollout-run',type=Path,default=ROOT/'results/wk-git-crc-long-reuse-20261022-01');p.add_argument('--heldout-run',type=Path,default=ROOT/'results/wk-git-crc-live-heldout-20261022-01');p.add_argument('--previous-policy-run',type=Path,default=ROOT/'results/wk-git-crc-agent16-20261023-01');p.add_argument('--prior-setup-run',type=Path);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));a=p.parse_args();start=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True)
 plan=dict(prior_setup_run=str(a.prior_setup_run.resolve())if a.prior_setup_run else None,previous_pair=str(a.previous_pair.resolve()),previous_policy_run=str(a.previous_policy_run.resolve()),source_run=str(a.source_run.resolve()),prior_priced_run=str(a.prior_priced_run.resolve()),prior_rollout_run=str(a.prior_rollout_run.resolve()),heldout_run=str(a.heldout_run.resolve()),selected_before_run_ns=time.time_ns(),heldout_seed=0x574B465245534831,future_jobs=16384,batch_jobs=32,blocks=8,copies=1,callers=32,guest_cpus=8,mode_order=['control','agent'],copy=2,scope='fixed previously measured eight-block5percent6-win policy and unchanged candidate/controller;new preselected32-object16MiB uniform production pack disjoint from retained calibration and earlier production objects;qualification sees only unchanged calibration pack;control first and reversed allocation/worker/calibration-arm order;old rollout allowance unchanged;full guest/preparation/archive/initial-readback costs charged,nonadditive standalone references;native default Git checks new expected index/hash once per guest,not a native-cost baseline;one new decision,no new candidate or per-call/whole-kernel claim;bounded same-distribution input transfer,not workload-family generalization;partial history and later analyst work excluded')
 packed(out/'plan.json.gz',plan);state=dict(complete=False,KVM_boots=0,phase='preparation');packed(out/'state.json.gz',state)
 for n in ['run.py','control.cpp','select.cpp','supervise.py']:(out/(n+'.gz')).write_bytes(gzip.compress((HERE/n).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));packed(out/(label+'.json.gz'),dict(argv=list(map(str,argv)),returncode=q.returncode,elapsed_ns=time.monotonic_ns()-before));q.check_returncode()
 try:
  if a.prior_setup_run:
   prior_state=record(a.prior_setup_run/'state.json.gz');prior_exit=record(a.prior_setup_run/'supervisor-exit.json.gz');assert prior_state['KVM_boots']==0 and prior_exit['returncode']==1;packed(out/'prior-failed-study.json.gz',dict(ns=prior_exit['elapsed_ns'],source=str(a.prior_setup_run.resolve()),actual_KVM_attempts=0,scope='actual failed host preparation before any KVM guest;source/raw retained;analyst repair work excluded'))
  for n in ['control.cpp','select.cpp']:(out/('previous-policy-'+n+'.gz')).write_bytes((a.previous_policy_run/(n+'.gz')).read_bytes())
  data=retained_work_members(a.source_run,{'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'})
  for n,v in data.items():(w/n).write_bytes(v)
  (out/'source-context.json.gz').write_bytes((a.source_run/'context.json.gz').read_bytes());(w/'support.h').write_bytes(gzip.decompress((a.prior_priced_run/'support.h.gz').read_bytes()));(out/'support.h.gz').write_bytes((a.prior_priced_run/'support.h.gz').read_bytes())
  for n in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/n).write_bytes(gzip.decompress((a.source_run/(n+'.gz')).read_bytes()))
  for folder,names in [('archive/experiments/rt-component-runtime/sha-init',['manager.h','bound.h','fixture.h']),('runtime/link/compiled',['load.h','link.h'])]:
   d=w/folder;d.mkdir(parents=True)
   for n in names:(d/n).write_bytes((w/n).read_bytes())
  retained=retained_work_members(a.heldout_run,{label+s for label in ['calibration','heldout']for s in ['.pack','.expected.idx','.expected.hash']})
  inputs={n:v for n,v in retained.items()if n.startswith('calibration')}
  for n,v in inputs.items():(w/n).write_bytes(v)
  repo=w/'heldout.git';environment=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
  def git(label,argv,data=None):
   before=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),cwd=w,input=data,capture_output=True,env=environment);(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));packed(out/(label+'.json.gz'),dict(argv=list(map(str,argv)),returncode=q.returncode,elapsed_ns=time.monotonic_ns()-before));q.check_returncode();return q.stdout
  git('fixture-init',['git','init','--bare',repo]);rng=random.Random(plan['heldout_seed']);objects=[]
  for i in range(32):objects.append(git('fixture-object-'+str(i),['git','--git-dir='+str(repo),'hash-object','-w','--stdin'],rng.randbytes(524288)).strip())
  pack=git('fixture-pack',['git','--git-dir='+str(repo),'pack-objects','--stdout','--window=0','--depth=0','--threads=1'],b'\n'.join(objects)+b'\n');(w/'heldout.pack').write_bytes(pack)
  index_hash=git('fixture-index',['git','index-pack','-o',w/'heldout.expected.idx',w/'heldout.pack']).strip();(w/'heldout.expected.hash').write_bytes(index_hash)
  ids={}
  for label,index_data in [('calibration',retained['calibration.expected.idx']),('previous',retained['heldout.expected.idx']),('heldout',(w/'heldout.expected.idx').read_bytes())]:ids[label]=sorted(x.split()[1].decode()for x in git('fixture-ids-'+label,['git','show-index'],index_data).splitlines())
  assert all(len(v)==len(set(v))==32 for v in ids.values())and not set(ids['heldout'])&(set(ids['calibration'])|set(ids['previous']))
  meta=record(a.heldout_run/'fixtures.json.gz');fresh=dict(seed=plan['heldout_seed'],requested_objects=32,distinct_objects=32,source_bytes=16777216,pack_bytes=len(pack),index_bytes=(w/'heldout.expected.idx').stat().st_size,expected_hash=index_hash.decode())
  packed(out/'fixtures.json.gz',dict(calibration=meta['calibration'],heldout=fresh));packed(out/'fixture-disjointness.json.gz',dict(calibration_object_ids=ids['calibration'],previous_production_object_ids=ids['previous'],heldout_object_ids=ids['heldout'],calibration_intersection_count=0,previous_production_intersection_count=0,seed_selected_before_measurement=True))
  for suffix in ['.pack','.expected.idx','.expected.hash']:inputs['heldout'+suffix]=(w/('heldout'+suffix)).read_bytes()
  includes=['-I',w,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];command('controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',IMAGE.parents[3]/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control']);common=time.monotonic_ns()-start;before=time.monotonic_ns();(w/'select.cpp').write_bytes((HERE/'select.cpp').read_bytes());(out/'select.cpp.gz').write_bytes(gzip.compress((HERE/'select.cpp').read_bytes()));(out/'previous-select.cpp.gz').write_bytes((a.prior_priced_run/'select.cpp.gz').read_bytes());command('selector',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',w/'select.cpp','-o',w/'select']);(out/'prior-rollout-report.csv.gz').write_bytes((a.prior_rollout_run/'report.csv.gz').read_bytes());(w/'prior-report.csv').write_bytes(gzip.decompress((a.prior_rollout_run/'report.csv.gz').read_bytes()));extra=time.monotonic_ns()-before;packed(out/'preparation.json.gz',dict(shared_ns=common,agent_extra_ns=extra));history=record(a.prior_priced_run/'plan.json.gz')['historical_charge_ns']+record(a.prior_priced_run/'clock.json.gz')['ns'];packed(out/'historical-charge.json.gz',dict(ns=history,scope='retained earlier priced prefix only;not complete history'))
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('agent32_guest',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={n:w/n for n in data};files.update(control=w/'control',select=w/'select');files['prior-report.csv']=w/'prior-report.csv';files.update({n:w/n for n in inputs});files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for n in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[n]=Path('/lib/x86_64-linux-gnu',n).resolve()
  modes=plan['mode_order']
  for mode in modes:
   label='copy-1-'+mode;state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);before=time.monotonic_ns();transport.guest(out,w,IMAGE,files,f'/ld.so --library-path / /git index-pack -o /output/native-oracle.idx /heldout.pack > /output/native-oracle.hash 2> /output/native-oracle.stderr\necho $? > /output/native-oracle.rc\n/control {mode} 2 0 512 heldout {common+extra} {history} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800);packed(out/(label+'-elapsed.json.gz'),dict(ns=time.monotonic_ns()-before))
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed;actual raw retained')
   print(label+' complete',flush=True)
  state.update(phase='archiving')
 except Exception as e:state.update(phase='stopped',error=str(e));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(e),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-start));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest')and entry.name!='heldout.git':archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
if __name__=='__main__':main()
