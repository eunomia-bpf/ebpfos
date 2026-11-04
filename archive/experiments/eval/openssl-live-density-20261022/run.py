#!/usr/bin/env python3
"""Measure a predeclared 49,152-job one-MiB live SHA future at sixteen callers."""
import argparse,csv,gzip,hashlib,importlib.util,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-compiler-refresh-20261021-01/build');p.add_argument('--control-run',type=Path,default=ROOT/'results/wk-openssl-control-scale-20261022-01');p.add_argument('--sequential-run',type=Path,default=ROOT/'results/wk-openssl-sequential-scale-20261022-01');p.add_argument('--baseline-run',type=Path,default=ROOT/'results/wk-openssl-threshold-reuse-20261022-01');p.add_argument('--mid-run',type=Path,default=ROOT/'results/wk-openssl-mid-reuse-20261022-01');p.add_argument('--four-case-run',type=Path,default=ROOT/'results/wk-sha-four-case-20261022-01');p.add_argument('--application-run',type=Path,default=ROOT/'results/wk-openssl-native-controls-20261022-01');p.add_argument('--setup-run',type=Path);p.add_argument('--small-run',type=Path,default=ROOT/'results/wk-openssl-small-live-20261022-02');p.add_argument('--large-run',type=Path,default=ROOT/'results/wk-openssl-live-agent-20261022-01');p.add_argument('--long-run',type=Path,default=ROOT/'results/wk-openssl-small-reuse-20261022-02');p.add_argument('--report-dir',type=Path,default=HERE);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));a=p.parse_args();start=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(work,target_is_directory=True);state=dict(complete=False,KVM_boots=0,phase='preparation',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 plan=dict(selected_before_run_ns=time.time_ns(),baseline_run=str(a.baseline_run.absolute()),mid_run=str(a.mid_run.absolute()),four_case_run=str(a.four_case_run.absolute()),application_run=str(a.application_run.absolute()),source_run=str(a.source_run.absolute()),control_run=str(a.control_run.absolute()),sequential_run=str(a.sequential_run.absolute()),large_run=str(a.large_run.absolute()),long_run=str(a.long_run.absolute()),small_run=str(a.small_run.absolute()),setup_run=str(a.setup_run.absolute())if a.setup_run else None,input_bytes=1<<20,future_jobs=49152,batch_jobs=16,blocks=32,copies=2,callers=16,guest_cpus=8,concurrent_guests=1,mode_orders=[['control','agent','native'],['native','agent','control']],scope='retained SHA batch128 candidate;original and unchanged batch16;live C++ selection on32 paired sixteen-caller windows;5 percent and24 wins against both controls;production on exercised base owners;publication between batches;native separate matched batch128 provider;hot1MiB retained input;49152-job horizon retained from prior eight-caller study;population16 chosen before execution;no new horizon tuning or causal cross-study density estimate;no unseen-input or new-algorithm claim;shared host',cost_scope='local decision fee=shared and agent-extra preparation+measured controller qualification+selector parse+prior observed16-owner publication/boundary subtotal;pre-main boot excluded from prediction;full observed mode cost includes boot,qualification,publication,production,checking,transport,teardown and all global remainder;shared preparation once per standalone mode,not additive;partial historical execution prefixes separate;earlier authoring/planning/harness/reporting/billing remain unpriced')
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','report.py','audit.py','control.cpp','supervise.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 for name in ['select.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();result=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));packed(out/(label+'.json.gz'),dict(returncode=result.returncode,elapsed_ns=time.monotonic_ns()-before));result.check_returncode();return result.stdout
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'};inputs=retained_work_members(a.source_run,names)
  for name,data in inputs.items():(work/name).write_bytes(data)
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h','compiler-record.json','native-no-fentry.json']:
   data=(a.source_run/(name+'.gz')).read_bytes();(out/('source-'+name+'.gz')).write_bytes(data)
   if name.endswith('.h'):(work/name).write_bytes(gzip.decompress(data))
  for folder,names2 in [('archive/experiments/rt-component-runtime/sha-init',['manager.h','bound.h','fixture.h']),('runtime/link/compiled',['load.h','link.h'])]:
   dest=work/folder;dest.mkdir(parents=True)
   for name in names2:(dest/name).write_bytes((work/name).read_bytes())
  (work/'stream-control.cpp').write_bytes(gzip.decompress((a.application_run/'stream-control.cpp.gz').read_bytes()));(out/'stream-control.cpp.gz').write_bytes(gzip.compress((work/'stream-control.cpp').read_bytes()))
  if b'__fentry__'in command('provider-relocations',['llvm-readelf-18','--relocs',work/'wksha.so']):raise RuntimeError('native provider inherited profiling')
  includes=['-I',work,'-I',work/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];command('controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',work/'control'])
  files={name:work/name for name in inputs};files['control']=work/'control';fixtures={};pattern=bytes((i*29+7)&255 for i in range(256))
  for size in [0,1,55,56,63,64,65,4096,1<<20]:
   path=work/('input-'+str(size));digest=hashlib.sha256()
   with path.open('wb')as stream:
    left=size
    while left:data=(pattern*4096)[:min(left,1<<20)];stream.write(data);digest.update(data);left-=len(data)
   expected=path.with_suffix('.sha256');expected.write_text(digest.hexdigest());files[path.name]=path;files[expected.name]=expected;fixtures[str(size)]=digest.hexdigest()
  packed(out/'fixtures.json.gz',fixtures);packed(out/'input-readback.json.gz',dict(all_byte_equal=all((work/n).read_bytes()==data for n,data in inputs.items()),files=len(inputs)));shared=time.monotonic_ns()-start;before=time.monotonic_ns();command('selector',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',HERE/'select.cpp','-o',work/'select']);extra=time.monotonic_ns()-before;files['select']=work/'select'
  history=record(a.baseline_run/'plan.json.gz')['partial_history_ns']+record(a.baseline_run/'supervisor-exit.json.gz')['elapsed_ns'];subtotals=[]
  for copy in [1,2]:
   guest=a.control_run/f'scale-{copy}';transitions=table(guest/'transitions.csv.gz');batches=table(guest/'batches.csv.gz');ns=sum(int(row['elapsed_ns'])for row in transitions if row['arm']=='proposal'and int(row['operation'])in[0,1,2])+sum(int(row['batch_ns'])for row in batches if row['stage']=='boundary'and row['arm']=='proposal');subtotals.append(ns)
  allowance=max(subtotals);plan.update(partial_history_ns=history,rollout_allowance_ns=allowance,prior_publication_subtotals_ns=subtotals);packed(out/'plan.json.gz',plan);packed(out/'preparation.json.gz',dict(shared_ns=shared,agent_extra_ns=extra))
  application_names=['openssl','ld.so','libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1'];application_root=a.application_run/'work/scale-1-guest/fs'
  for name in application_names:files[name]=application_root/name;assert files[name].is_file()
  packed(out/'application-inputs.json.gz',dict(source=str(application_root.absolute()),names=application_names))
  path=HERE.parent/'git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('sha_live_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  for copy,order in enumerate(plan['mode_orders'],1):
   costs={}
   for mode in order:
    label=f'copy-{copy}-{mode}';state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);begin=time.monotonic_ns();packed(out/(label+'-attempt.json.gz'),dict(started_ns=time.time_ns()));transport.guest(out,work,IMAGE/'arch/x86/boot/bzImage',files,f'/control {mode} {copy} 3072 {shared+extra} {history} {allowance} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800);elapsed=time.monotonic_ns()-begin;packed(out/(label+'-elapsed.json.gz'),dict(ns=elapsed));costs[mode+'_guest_ns']=elapsed
    if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' actual failure; raw retained')
    if mode=='agent':costs['keep']=int(table(out/label/'decision.csv.gz')[0]['keep_local'])
    print(label+' complete',flush=True)
   costs.update(shared_preparation_ns=shared,agent_extra_preparation_ns=extra,control_total_ns=shared+costs['control_guest_ns'],native_total_ns=shared+costs['native_guest_ns'],agent_total_ns=shared+extra+costs['agent_guest_ns']);packed(out/f'costs-{copy}.json.gz',costs)
  state.update(phase='archiving')
 except Exception as error:state.update(phase='stopped',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-start));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in work.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True);subprocess.run([sys.executable,HERE/'audit.py',out,'--report',a.report_dir/'results.csv'],cwd=ROOT,check=True)
if __name__=='__main__':main()
