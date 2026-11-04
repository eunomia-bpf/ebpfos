#!/usr/bin/env python3
"""Measure original, unchanged/proposed SHA replacements and matched native jobs in sequential KVM guests."""
import argparse,gzip,hashlib,importlib.util,json,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def packed(p,d):p.write_bytes(gzip.compress(json.dumps(d).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-compiler-refresh-20261021-01/build');p.add_argument('--control-run',type=Path,default=ROOT/'results/wk-openssl-control-scale-20261022-01');p.add_argument('--application-run',type=Path,default=ROOT/'results/wk-openssl-sequential-scale-20261022-01');p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path);a=p.parse_args();started=time.monotonic();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve())),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=out/'work';w.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve())),target_is_directory=True);source=a.source_run.resolve();state=dict(complete=False,KVM_attempts=0,phase='preparation');packed(out/'state.json.gz',state)
 plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(source),application_run=str(a.application_run.absolute()),controller_reference_run=str(a.control_run.absolute()),copies=2,concurrent_guests=1,guest_vcpus=8,workers=[1,2,4],sizes=[64<<20],blocks=20,replays=2,arms=['original','unchanged','proposal','native-16','native-128'],placement='caller CPU=caller%8;window starts2*block+replay+8*(copy-1);combined copies visit every16-caller start five times per arm/fanout',orders='five cyclic positions;forward/reverse groups;each arm8 times per position/copy/fanout;copy2 reverses allocation,fanouts,base order',clock='HPET',CPU_counter='PERF_COUNT_SW_TASK_CLOCK',inherit=True,sampling=False,CPU_scope='child enable before release through exit;includes descendants;excludes controller CPU;shared guest scheduling may affect task-clock',wall_scope='fork,release,exec,wait,counter setup;counter readout and digest/receipt checking afterward',scope='64MiB hot-file OpenSSL jobs;original and unchanged compiled batch16,proposal compiled batch128;matched native-source batch16/128 through same retained public provider;private owners and actual compiled-manager publications;forced comparison,no agent decision or savings credit,no whole-kernel overhead claim')
 if a.prior_run:plan['prior_runs']=[str(x.absolute())for x in a.prior_run]
 packed(out/'plan.json.gz',plan)
 for name in ['run.py','control.cpp','report.py','audit.py']:
  if(HERE/name).exists():(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'};restored=retained_work_members(source,names)
  for name,data in restored.items():(w/name).write_bytes(data)
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h','compiler-record.json','native-no-fentry.json']:
   data=(source/(name+'.gz')).read_bytes();(out/('source-'+name+'.gz')).write_bytes(data)
   if name.endswith('.h'):(w/name).write_bytes(gzip.decompress(data))
  (w/'stream-control.cpp').write_bytes(gzip.decompress((a.application_run/'stream-control.cpp.gz').read_bytes()));(out/'stream-control.cpp.gz').write_bytes(gzip.compress((w/'stream-control.cpp').read_bytes()))
  for d in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:d.mkdir(parents=True)
  for name in ['manager.h','bound.h','fixture.h']:(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
  for name in ['load.h','link.h']:(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
  relocations=command(out,['llvm-readelf-18','--relocs',w/'wksha.so'],'native-provider-relocations')
  if b'__fentry__'in relocations:raise RuntimeError('native provider retains inherited profiling')
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller')
  files={name:w/name for name in names|{'control'}}
  applications=['openssl','ld.so','libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1'];app_root=a.application_run/'work/scale-1-guest/fs'
  for name in applications:files[name]=app_root/name;assert files[name].is_file()
  packed(out/'application-inputs.json.gz',dict(source=str(app_root.absolute()),names=applications,files_byte_equal_to_retained_guest=True))
  pattern=bytes((i*29+7)&255 for i in range(256));fixtures={}
  for size in [0,1,55,56,63,64,65,4096,64<<20]:
   path=w/('input-'+str(size));digest=hashlib.sha256()
   with path.open('wb')as stream:
    left=size
    while left:
     data=(pattern*4096)[:min(left,1<<20)];stream.write(data);digest.update(data);left-=len(data)
   expected=path.with_suffix('.sha256');expected.write_text(digest.hexdigest());files[path.name]=path;files[expected.name]=expected;fixtures[str(size)]=digest.hexdigest()
  packed(out/'fixtures.json.gz',fixtures);packed(out/'input-readback.json.gz',dict(all_byte_equal=all((w/n).read_bytes()==v for n,v in restored.items()),reused_artifacts=len(restored)))
  path=HERE.parent/'git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('sha_scale_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  def guest(copy):
   label='scale-'+str(copy);packed(out/(label+'-attempt.json.gz'),dict(copy=copy,started_ns=time.time_ns()));transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',files,f'/control {copy} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=3600)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' stopped at actual failure')
   packed(out/(label+'-finish.json.gz'),dict(copy=copy,finished_ns=time.time_ns()))
   print(label+' complete',flush=True)
  for copy in [1,2]:
   state.update(phase='sequential guest '+str(copy),KVM_attempts=copy);packed(out/'state.json.gz',state);guest(copy)
  state.update(phase='archiving')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  temporary=out/'work.tar.gz.partial'
  with tarfile.open(temporary,'w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  temporary.replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(phase='complete',complete=True)
  packed(out/'state.json.gz',state)
 if not state['complete']:raise SystemExit(1)
 report_args=[sys.executable,HERE/'report.py',out]+(['--report-dir',a.report_dir]if a.report_dir else[])
 if(HERE/'report.py').exists():subprocess.run(report_args,cwd=ROOT,check=True)
 if(HERE/'audit.py').exists():
  subprocess.run([sys.executable,HERE/'audit.py',out,'--report',(a.report_dir or HERE)/'results.csv'],cwd=ROOT,check=True)
  subprocess.run(report_args,cwd=ROOT,check=True)
if __name__=='__main__':main()
