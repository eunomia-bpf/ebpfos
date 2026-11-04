#!/usr/bin/env python3
"""Qualify with the existing cost rule; run future jobs only for retained proposals."""
import argparse,csv,gzip,importlib.util,io,json,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
SOURCE=Path(__file__).resolve();HERE=SOURCE.parent;ROOT=HERE.parents[2];RESIDENT=HERE.parent/'git-crc-resident-20261021'
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-mixed-concurrent-20261021-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'),help='external regenerable scratch; compressed evidence stays under --out');p.add_argument('--report-dir',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--history-charge-ns',type=int);p.add_argument('--current-prefix-ns',type=int,default=0);p.add_argument('--scope');p.add_argument('--uniform-only',action='store_true');p.add_argument('--controller',type=Path,default=HERE/'control.cpp');a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute();out.mkdir();w=out/'work'
 if a.work_root:
  a.work_root.mkdir(parents=True,exist_ok=True);backing=Path(mkdtemp(prefix=out.parent.name+'-'+out.name+'-',dir=a.work_root.resolve()));w.symlink_to(backing,target_is_directory=True)
 else:w.mkdir()
 source=a.source_run.resolve();fixtures=a.fixtures.resolve();history=a.history_charge_ns if a.history_charge_ns is not None else max(int(table(source/f'compiled-{copy}/decision.csv.gz')[0]['fee_ns'])for copy in [1,2]);state=dict(complete=False,KVM_boots=0,phase='preparation');packed(out/'state.json.gz',state)
 plan=dict(prior_runs=[str(p.resolve())for p in a.prior_run],selected_before_run_ns=time.time_ns(),source_run=str(source),fixtures=str(fixtures),cases=['uniform'],copies=2,blocks=32,future_jobs=8192,minimum_gain_percent=5,minimum_wins=24,historical_charge_ns=history,history_scope='maximum prior recorded charged authoring prefix; retained unchanged and added to current reuse fee; inherited omissions remain',reuse_scope='shared host preparation plus this episode calibration/selection and future wall outside all timed jobs; includes guest setup, loading, publication, output checking and teardown; future reference/native audit job time is reported separately, not charged as production work',exclusions='earlier research trials are separate; candidate creation is pre-existing and retained in history ledger; research harness construction, report writing and money/token billing remain unpriced; accounted reuse net is not full agent net',scope='fixed previously qualified CRC candidate and pre-existing uniform2MiB pack; resident qualification and predeclared8192-job horizon; no new source proposal,compiler run or verifier rule',orders='two independent uniform-pack copies; three calibration instances remain resident; allocation and six variant orders reverse by copy; future reference/selected pairs alternate; native/default audit each16th job')
 plan['cases']=['mixed'];plan.update(mix_slots=['uniform','uniform','source','delta'],routing='slots[(block+block/16)%4]; same pack per block across all arms; every16th native audit balances50/25/25',scope='retained three premeasured packs; new50percent uniform/25percent source/25percent delta qualification episode; unchanged candidate,5percent/24of32 and8192-job cost rule; new harness/reporting/billing unpriced; historical authoring unpaid',orders='32 eight-job calibration blocks;six variant orders reverse in copy2;native controls alternate before/after;future reference/selected batch order alternates;native audits each16th future batch;caller creation/fork order reverses by copy')
 plan.update(callers=8,guest_vcpus=8,future_batches=1024,selector_sample='floor(batch_ns/8);aggregate batch wall time per completed job,not isolated call latency',routing='slots[(block+worker)%4];every batch contains4 uniform/2 source/2 delta jobs;all arms share assignment',scope='retained mixed packs and unchanged CRC candidate;8 parallel callers on8 guest CPUs;fixed5percent/24of32/8192-job cost rule;1024 future batches only if retained;harness/reporting/billing unpriced;historical authoring unpaid')
 packs=['uniform','source','delta']
 if a.uniform_only:
  packs=['uniform'];plan.update(cases=['uniform-large'],uniform_only=True,mix_slots=['uniform']*4,routing='all eight callers process the same preselected uniform pack',scope='retained CRC candidate; new preselected larger uniform pack on eight callers/eight CPUs; unchanged5percent/24of32/8192-job rule; fixture construction and qualification charged; harness/reporting/billing unpriced; historical authoring unpaid')
 if a.scope:plan['scope']=a.scope
 if a.current_prefix_ns:plan['exclusions']='current proposal authoring/build prefix is charged explicitly; current elapsed prefix includes planning/harness/source work before input capture; earlier trials, later reporting and billing remain unpriced; historical charge retained; no full agent net'
 if a.uniform_only:plan['exclusions']='current deterministic fixture construction prefix charged explicitly; no new candidate authoring; earlier planning/harness creation, later reporting and billing remain unpriced; historical charge retained; no full agent net'
 plan['current_prefix_ns']=a.current_prefix_ns
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py','control.cpp','support.h','select.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((a.controller if name=='control.cpp'else(HERE if name in ['run.py','report.py'] else RESIDENT)/name).read_bytes()))
 try:
  (w/'support.h').write_bytes(gzip.decompress((out/'support.h.gz').read_bytes()))
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};restored=retained_work_members(source,names)
  (out/'source-context.json.gz').write_bytes((source/'context.json.gz').read_bytes())
  for name,data in restored.items():(w/name).write_bytes(data)
  (out/'executed-qualification.py.gz').write_bytes(gzip.compress(SOURCE.read_bytes()))
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
  for directory in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:directory.mkdir(parents=True)
  for name in ['manager.h','bound.h','fixture.h']:(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
  for name in ['load.h','link.h']:(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
  (out/'pack-fixtures.json.gz').write_bytes((fixtures/'pack-fixtures.json.gz').read_bytes())
  wanted={f'work/{pack}{suffix}'for pack in packs for suffix in ['.pack','.expected.idx','.expected.hash']};found=set()
  with tarfile.open(fixtures/'work.tar.gz','r|gz')as archive:
   for member in archive:
    if member.name in wanted:(w/Path(member.name).name).write_bytes(archive.extractfile(member).read());found.add(member.name)
  if found!=wanted:raise FileNotFoundError('retained mixed inputs incomplete')
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];lib=IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,a.controller,lib,'-lelf','-lz','-lzstd','-o',w/'control'],'controller')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror',RESIDENT/'select.cpp','-o',w/'select'],'selector')
  packed(out/'input-readback.json.gz',dict(source_run=str(source),all_byte_equal=all((w/n).read_bytes()==v for n,v in restored.items()),files=sorted(restored)))
  path=HERE.parent/'git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('reuse_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));prior_ns=sum(json.loads(gzip.decompress((p.resolve()/'clock.json.gz').read_bytes()))['ns']for p in a.prior_run);preparation=time.monotonic_ns()-started+prior_ns+a.current_prefix_ns;packed(out/'preparation.json.gz',dict(ns=preparation,prior_failed_preparation_ns=prior_ns,current_authoring_build_prefix_ns=a.current_prefix_ns))
  files={n:w/n for n in names};files['control']=w/'control';files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  for copy in [1,2]:
   for case in plan['cases'][::1 if copy==1 else-1]:
    selected=dict(files,**{pack+suffix:w/(pack+suffix)for pack in packs for suffix in ['.pack','.expected.idx','.expected.hash']});episode=out/(case+'-'+str(copy));episode.mkdir();cal=case+'-calibration-'+str(copy);before=time.monotonic_ns();state.update(phase=cal,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state)
    transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',selected,f'/control calibration {copy} 0 32 > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',cal,timeout=1800)
    calibration_wall=time.monotonic_ns()-before
    if gzip.decompress((out/cal/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(cal+' failed')
    input_csv=episode/'calibration.csv';input_csv.write_bytes(gzip.decompress((out/cal/'batches.csv.gz').read_bytes()));decision_started=time.monotonic_ns();result=command(out,[w/'select',input_csv,str(preparation+calibration_wall),str(history),'8192'],case+'-select-'+str(copy));decision_wall=time.monotonic_ns()-decision_started;input_csv.unlink();(episode/'decision.csv.gz').write_bytes(gzip.compress(result));decision=list(csv.DictReader(io.StringIO(result.decode())))[0];keep=int(decision['keep_reuse']);future=case+'-future-'+str(copy)
    if not keep:
     state.update(phase=case+' rejected '+str(copy));packed(out/'state.json.gz',state)
     packed(episode/'costs.json.gz',dict(shared_preparation_ns=preparation,calibration_wall_ns=calibration_wall,decision_wall_ns=decision_wall,qualification_actual_ns=preparation+calibration_wall+decision_wall,future_wall_ns=0,future_skipped=True,reason='fixed cost rule rejects; no future jobs or optimization credit'))
     print(case+' copy'+str(copy)+' rejected after qualification; no future guest',flush=True);continue
    state.update(phase=future,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);before=time.monotonic_ns()
    future_files=selected
    transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',future_files,f'/control future {copy} {keep} 1024 > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',future,timeout=3600)
    future_wall=time.monotonic_ns()-before;packed(episode/'costs.json.gz',dict(shared_preparation_ns=preparation,calibration_wall_ns=calibration_wall,decision_wall_ns=decision_wall,qualification_actual_ns=preparation+calibration_wall+decision_wall,future_wall_ns=future_wall))
    if gzip.decompress((out/future/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(future+' failed')
    print(case+' copy'+str(copy)+' reuse='+str(keep)+' history='+decision['keep_history'],flush=True)
  state.update(complete=False,phase='archiving')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started))
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 argv=[sys.executable,HERE/'report.py',out]
 if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
 subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
