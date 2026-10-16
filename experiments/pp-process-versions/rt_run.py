#!/usr/bin/env python3
"""Run RT's combined entry/view manager over the focused native image."""
import argparse,gzip,hashlib,json,shutil,subprocess,sys,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];RT=ROOT/'experiments/rt-live'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--reuse-objects',type=Path,required=True);p.add_argument('--arm',choices=['native','compiled','all'],default='all');p.add_argument('--file-mappings',action='store_true');p.add_argument('--rebind-mappings',action='store_true',help='update existing VMAs; includes the file-mapping regression');p.add_argument('--aligned-mappings',action='store_true',help='exercise address-dependent split policy; includes VMA regressions');p.add_argument('--late-views',action='store_true',help='publish the aligned version after both BusyBox groups start; import via pidfd_getfd');p.add_argument('--delegated-views',action='store_true',help='use capability-free UID1000 workers and a matching-UID descriptor courier');p.add_argument('--three-policy-callers',action='store_true',help='race unprivileged mprotect callers against all three imported versions');a=p.parse_args();a.delegated_views=a.delegated_views or a.three_policy_callers;a.late_views=a.late_views or a.delegated_views;a.aligned_mappings=a.aligned_mappings or a.late_views;a.rebind_mappings=a.rebind_mappings or a.aligned_mappings;a.file_mappings=a.file_mappings or a.rebind_mappings;w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 def pack(name,data):(o/(name+'.gz')).write_bytes(gzip.compress(data))
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(label+'.log',json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2500:])
  return r.stdout
 try:
  names=['rt_control.cpp','process_control.cpp','shared_control.cpp','manager_client.h','view_manager.h','process_worker.c','shared_worker.c','shared_transport.h','channels.h','inherited_control.cpp','abi.h','rt_run.py']
  if a.file_mappings:names+=['file_mapping.h','file_control.cpp']
  if a.rebind_mappings:names+=['rebind.h','rebind_worker.c','rebind_control.cpp']
  if a.aligned_mappings:names+=['aligned.h','aligned_worker.c','aligned_control.cpp','aligned_policy.bpf.c']
  if a.late_views:names+=['late_view.h']
  if a.delegated_views:names+=['delegated_view.h','view_courier.c']
  if a.three_policy_callers:names+=['three_policy_callers.h']
  for name in names:pack(name,(HERE/name).read_bytes())
  for name in ['function_entries.h','function_entries.bpf.c','function_views.h','function_views.bpf.c','function_views_client.h','entry_build.py']:pack('rt-'+name,(RT/name).read_bytes())
  includes=['-I',ROOT/'kernel/include/uapi','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I','/usr/include/x86_64-linux-gnu']
  run('combined-manager-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2','-DRT_PROCESS_VIEWS',*includes,'-c',RT/'function_entries.bpf.c','-o',w/'view-manager.o'])
  run('combined-manager-bytecode',['llvm-objdump-18','-dr',w/'view-manager.o'])
  # Verify the normal entry manager remains byte-identical with views off.
  previous=w/'previous';previous.mkdir(exist_ok=True)
  for name in ['function_entries.h','function_entries.bpf.c']:(previous/name).write_bytes(run('previous-'+name,['git','show','HEAD:experiments/rt-live/'+name]))
  for label,source in [('before',previous/'function_entries.bpf.c'),('after',RT/'function_entries.bpf.c')]:
   run('default-'+label,['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,'-c',source,'-o',w/('default-'+label+'.o')])
   run('default-'+label+'-code',['llvm-objcopy-18','--dump-section','syscall='+str(w/('default-'+label+'.code')),w/('default-'+label+'.o')])
  before=(w/'default-before.code').read_bytes();after=(w/'default-after.code').read_bytes();assert before==after
  pack('default-compatibility.json',json.dumps(dict(bytes=len(before),instructions=len(before)//8,unchanged=before==after,scope='existing manage program; RT_PROCESS_VIEWS disabled')).encode())
  for label in ['deny','allow','helper','wrong-return']:(w/(label+'.o')).write_bytes(gzip.decompress((a.reuse_objects/(label+'.o.gz')).read_bytes()))
  if a.aligned_mappings:run('aligned-policy-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,'-c',HERE/'aligned_policy.bpf.c','-o',w/'aligned.o'])
  for source,name in [('process_worker.c','worker'),('shared_worker.c','shared-worker')]:run(name+'-build',['gcc','-O2','-static','-DPP_PIPE_CHANNELS',*(['-DPP_INHERITED_OBJECTS']if name=='shared-worker'else[]),HERE/source,'-o',w/name])
  for source,entry in [('process_control.cpp','pp_process_control_main'),('inherited_control.cpp','pp_shared_control_main')]:
   run(source+'-build',['clang++-18','-O2','-std=c++17','-DPP_VERIFIED_MANAGER','-DPP_RT_MANAGER','-DPP_PIPE_CHANNELS','-Dmain='+entry,*includes,'-c',HERE/source,'-o',w/(source+'.o')])
  extra=[]
  if a.file_mappings:
   run('file-worker-build',['gcc','-O2','-static','-DPP_FILE_MAPPINGS',HERE/'process_worker.c','-o',w/'file-worker'])
   run('file-controller-build',['clang++-18','-O2','-std=c++17','-DPP_VERIFIED_MANAGER','-DPP_RT_MANAGER','-DPP_PIPE_CHANNELS','-DPP_FILE_MAPPINGS','-Dmain=pp_file_process_main',*includes,'-c',HERE/'process_control.cpp','-o',w/'file-controller.o'])
   extra=['-DPP_FILE_VIEWS',w/'file-controller.o',HERE/'file_control.cpp']
  if a.rebind_mappings:
   run('rebind-worker-build',['gcc','-O2','-static',HERE/'rebind_worker.c','-o',w/'rebind-worker'])
   run('rebind-controller-build',['clang++-18','-O2','-std=c++17','-DPP_VERIFIED_MANAGER','-DPP_RT_MANAGER','-DPP_PIPE_CHANNELS',*includes,'-c',HERE/'rebind_control.cpp','-o',w/'rebind-controller.o'])
   extra+=['-DPP_REBIND_VIEWS',w/'rebind-controller.o']
  if a.aligned_mappings:
   if a.delegated_views:run('view-courier-build',['gcc','-O2','-static',HERE/'view_courier.c','-o',w/'view-courier'])
   run('aligned-worker-build',['gcc','-O2','-static',*(['-DPP_LATE_VIEWS','-pthread']if a.late_views else[]),*(['-DPP_DELEGATED_VIEWS']if a.delegated_views else[]),*(['-DPP_THREE_VIEWS']if a.three_policy_callers else[]),HERE/'aligned_worker.c','-o',w/'aligned-worker'])
   run('aligned-controller-build',['clang++-18','-O2','-std=c++17','-DPP_RT_MANAGER','-DPP_PIPE_CHANNELS',*(['-DPP_LATE_VIEWS']if a.late_views else[]),*(['-DPP_DELEGATED_VIEWS']if a.delegated_views else[]),*(['-DPP_THREE_VIEWS']if a.three_policy_callers else[]),*includes,'-c',HERE/'aligned_control.cpp','-o',w/'aligned-controller.o'])
   extra+=['-DPP_ALIGNED_VIEWS',w/'aligned-controller.o']
  run('rt-control-build',['clang++-18','-O2','-static','-std=c++17',*includes,HERE/'rt_control.cpp',w/'process_control.cpp.o',w/'inherited_control.cpp.o',*extra,'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'rt-control'])
  files={name:w/name for name in ['rt-control','worker','shared-worker','view-manager.o','deny.o','allow.o','helper.o','wrong-return.o']};files['process-worker']=w/'worker'
  if a.file_mappings:files['file-worker']=w/'file-worker'
  if a.rebind_mappings:files['rebind-worker']=w/'rebind-worker'
  if a.aligned_mappings:files.update({'aligned-worker':w/'aligned-worker','aligned.o':w/'aligned.o'})
  if a.delegated_views:files['view-courier']=w/'view-courier'
  for name,path in files.items():pack(name,path.read_bytes())
  image=a.image.resolve();pack('context.json',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),scope='combined RT entry manager and per-process memory views; retained native pair API; no whole-image batch')).encode())
  sys.path.insert(0,str(RT));from component_run import guest
  for arm in ['native','compiled']if a.arm=='all'else[a.arm]:
   launch='/rt-control '+arm+' > /output/rt-control.log 2>&1\necho $? > /output/rt-control.rc\n'
   if a.file_mappings:launch='/bin/busybox mkdir /file-store\n/bin/busybox mount -t ramfs ramfs /file-store > /output/file-mount.log 2>&1\necho $? > /output/file-mount.rc\n'+launch
   guest(w/'guests'/o.name,o,image,files,launch,arm)
   for step in ['rt-control','control','shared']+(['file','file-mount']if a.file_mappings else[])+(['rebind']if a.rebind_mappings else[])+(['aligned']if a.aligned_mappings else[]):
    code=gzip.decompress((o/arm/(step+'.rc.gz')).read_bytes()).strip()
    if code!=b'0':raise RuntimeError(arm+' '+step+' rc='+repr(code))
   print(arm+' combined RT KVM passed',flush=True)
 except BaseException:pack('failure.log',traceback.format_exc().encode());raise
if __name__=='__main__':main()
