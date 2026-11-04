#!/usr/bin/env python3
"""Measure unchanged SHA replacement at scale in two concurrent KVM guests."""
import argparse,gzip,hashlib,importlib.util,json,subprocess,sys,tarfile,tempfile,time,traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def packed(p,d):p.write_bytes(gzip.compress(json.dumps(d).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--scale-run',type=Path,default=ROOT/'results/wk-openssl-cpu-scale-20261022-03');p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--report-dir',type=Path);a=p.parse_args();started=time.monotonic();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve())),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=out/'work';w.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve())),target_is_directory=True);scale=a.scale_run.absolute();scale_plan=json.loads(gzip.decompress((scale/'plan.json.gz').read_bytes()));source=Path(scale_plan['source_run']).resolve();state=dict(complete=False,KVM_attempts=0,phase='preparation');packed(out/'state.json.gz',state)
 prior=[Path(x)for x in scale_plan.get('prior_runs',[])]+[scale];charges=[]
 from decimal import Decimal
 for index,run in enumerate(prior):
  data=(run/'clock.json.gz').read_bytes();(out/f'prior-clock-{index}.json.gz').write_bytes(data);clock=json.loads(gzip.decompress(data));ns=int(clock['ns'])if'ns'in clock else int(Decimal(str(clock['seconds']))*10**9);charges.append(dict(source=str(run),ns=ns))
 plan=dict(selected_before_run_ns=time.time_ns(),source_run=str(source),scale_run=str(scale),prior_execution_prefix_ns=sum(c['ns']for c in charges),charges=charges,copies=2,concurrent_guests=2,guest_vcpus=8,workers=[8,16],sizes=[64<<20],blocks=24,replays=2,arms=['original','unchanged','proposal'],placement='caller CPU=caller%8;active window starts2*block+replay+8*(copy-1);48 paired windows per fanout/copy,each start occurs three times;16 callers share8 guest CPUs',orders='all6 three-arm permutations,each repeated8 times;each arm16 times per position;copy2 reverses allocation,fanouts and arm order',clock='HPET',CPU_counter='PERF_COUNT_SW_TASK_CLOCK',inherit=True,sampling=False,CPU_scope='child enable before release through exit;includes descendants;excludes controller CPU;guest scheduled time can include host descheduling',wall_scope='fork,release,exec,wait,counter setup;counter readout and digest/receipt checking afterward',scope='qualification measurements only;original and unchanged batch16,proposal batch128,private owners;retained Linux SHA bodies and clean public OpenSSL provider unchanged;compiled manager publishes unchanged/proposal;no native hooks,agent decision,future observation or credit;not whole-kernel overhead',cost_scope='prior source study execution prefixes plus this study through guest execution;concurrent guests charged once;final archival/report/audit,earlier SHA development,additional qualification and rollout unpriced;projected horizon credits are not observed payback')
 if a.prior_run:plan['prior_runs']=[str(x.absolute())for x in a.prior_run]
 packed(out/'plan.json.gz',plan)
 (out/'source-scale-plan.json.gz').write_bytes((scale/'plan.json.gz').read_bytes())
 for name in ['run.py','control.cpp','report.py','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'};restored=retained_work_members(source,names)
  for name,data in restored.items():(w/name).write_bytes(data)
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h','compiler-record.json','native-no-fentry.json']:
   data=(source/(name+'.gz')).read_bytes();(out/('source-'+name+'.gz')).write_bytes(data)
   if name.endswith('.h'):(w/name).write_bytes(gzip.decompress(data))
  (w/'stream-control.cpp').write_bytes((HERE.parent/'openssl-stream-20261020/control.cpp').read_bytes());(out/'stream-control.cpp.gz').write_bytes(gzip.compress((w/'stream-control.cpp').read_bytes()))
  for d in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:d.mkdir(parents=True)
  for name in ['manager.h','bound.h','fixture.h']:(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
  for name in ['load.h','link.h']:(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
  relocations=command(out,['llvm-readelf-18','--relocs',w/'wksha.so'],'native-provider-relocations')
  if b'__fentry__'in relocations:raise RuntimeError('native provider retains inherited profiling')
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller')
  files={name:w/name for name in names|{'control'}}
  for name,path in [('openssl','/usr/bin/openssl'),('ld.so','/lib64/ld-linux-x86-64.so.2')]+[(n,'/lib/x86_64-linux-gnu/'+n)for n in ['libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1']]:files[name]=Path(path).resolve()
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
   label='scale-'+str(copy);packed(out/(label+'-attempt.json.gz'),dict(copy=copy,started_ns=time.time_ns()));transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',files,f'/control {copy} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' stopped at actual failure')
   print(label+' control measurement complete',flush=True)
  state.update(phase='two concurrent guests',KVM_attempts=2);packed(out/'state.json.gz',state)
  with ThreadPoolExecutor(max_workers=2)as pool:
   futures=[pool.submit(guest,copy)for copy in [1,2]];errors=[]
   for future in futures:
    try:future.result()
    except Exception as error:errors.append(str(error))
  if errors:raise RuntimeError('; '.join(errors))
  state.update(phase='archiving')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started,scope='this execution prefix through guest run;before final archive/report/audit'))
  temporary=out/'work.tar.gz.partial'
  with tarfile.open(temporary,'w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  temporary.replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(phase='complete',complete=True)
  packed(out/'state.json.gz',state);argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
if __name__=='__main__':main()
