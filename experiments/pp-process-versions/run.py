#!/usr/bin/env python3
"""Focused per-view VMA policy run; Python only builds, transports and reports."""
import argparse,gzip,hashlib,io,json,shlex,shutil,subprocess,sys,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--arm',choices=['all','native','compiled'],default='all');p.add_argument('--source-bitcode',type=Path);p.add_argument('--elf-plugin',type=Path);p.add_argument('--process-views',action='store_true');p.add_argument('--reuse-objects',type=Path);p.add_argument('--ownership',action='store_true');p.add_argument('--shared-objects',action='store_true');p.add_argument('--separate-consumer',action='store_true');p.add_argument('--verified-manager',action='store_true');a=p.parse_args()
 if bool(a.source_bitcode)!=bool(a.elf_plugin):p.error('--source-bitcode and --elf-plugin are required together')
 if a.shared_objects and not a.process_views:p.error('--shared-objects requires --process-views')
 if a.separate_consumer and not a.process_views:p.error('--separate-consumer requires --process-views')
 if a.verified_manager and not a.process_views:p.error('--verified-manager requires --process-views')
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);work=a.work.resolve();work.mkdir(parents=True,exist_ok=True)
 def command(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 try:
  for name in ['probe.c','abi.h','policy.bpf.c','control.cpp','worker.c','run.py','source_policy.cpp','process_control.cpp','process_worker.c','ownership_control.cpp','shared_control.cpp','shared_worker.c','shared_transport.h','channels.h']:
   packed(out/(name+'.gz'),(HERE/name).read_bytes())
  contract=ROOT/'kernel/kernel/ebpfos/function_contract.h';packed(out/'function_contract.h.gz',contract.read_bytes());shutil.copyfile(contract,work/'function_contract.h')
  arguments=ROOT/'kernel/kernel/ebpfos/function_arguments.h';packed(out/'function_arguments.h.gz',arguments.read_bytes());shutil.copyfile(arguments,work/'function_arguments.h')
  binding=ROOT/'kernel/kernel/ebpfos/function_binding.h';packed(out/'function_binding.h.gz',binding.read_bytes());shutil.copyfile(binding,work/'function_binding.h')
  if a.process_views:
   views=ROOT/'kernel/kernel/ebpfos/function_views.h';packed(out/'function_views.h.gz',views.read_bytes());shutil.copyfile(views,work/'function_views.h')
   implementation=ROOT/'kernel/kernel/ebpfos/function_views.c';packed(out/'function_views.c.gz',implementation.read_bytes());shutil.copyfile(implementation,work/'function_views.c')
   packed(out/'view_owner.c.gz',(HERE/'view_owner.c').read_bytes());shutil.copyfile(HERE/'view_owner.c',work/'view_owner.c')
   support=ROOT/'kernel/kernel/ebpfos/syscall_kfuncs.h';packed(out/'syscall_kfuncs.h.gz',support.read_bytes());shutil.copyfile(support,work/'syscall_kfuncs.h')
  for name in ['probe.c','abi.h']:shutil.copyfile(HERE/name,work/name)
  if a.separate_consumer:
   packed(out/'view_peer.c.gz',(HERE/'view_peer.c').read_bytes());shutil.copyfile(HERE/'view_peer.c',work/'view_peer.c')
   packed(out/'boundary_control.cpp.gz',(HERE/'boundary_control.cpp').read_bytes())
  (work/'Makefile').write_text('obj-m += probe.o\n'+('obj-m += view_owner.o\nccflags-y += -DPP_PROCESS_VIEWS\n'if a.process_views else'')+('obj-m += view_peer.o\nccflags-y += -DPP_SEPARATE_CONSUMER\n'if a.separate_consumer else''))
  base=ROOT/'.build/kvm-test-kernel-x86_64';image=base/'arch/x86/boot/bzImage'
  # Match the actual #63 oracle ABI. Current bpf_prog_aux has grown; using
  # current headers against this image reads the wrong cold metadata offsets.
  source=work/'native-source';prepared=work/'native-build'
  if not source.exists():
   source.mkdir();snapshot=command('native-source',['git','-C',ROOT/'kernel','archive','b809cfaaf37b','include','arch/x86','scripts','tools/include','tools/objtool','Makefile','Kbuild'])
   with tarfile.open(fileobj=io.BytesIO(snapshot))as archive:archive.extractall(source,filter='data')
   prepared.mkdir()
   for entry in base.iterdir():
    if entry.name in ['Makefile','source','include','.config']:continue
    (prepared/entry.name).symlink_to(entry)
   shutil.copytree(base/'include',prepared/'include',symlinks=True);shutil.copyfile(base/'.config',prepared/'.config');(prepared/'source').symlink_to(source)
  command('module-build',['make','-s','-C',source,'O='+str(prepared),'M='+str(work),'modules','-j2'])
  command('module-disassembly',['objdump','-dr',work/'probe.o'])
  if a.process_views:
   packed(out/'view_owner.ko.gz',(work/'view_owner.ko').read_bytes());command('owner-disassembly',['objdump','-dr',work/'view_owner.o'])
  if a.separate_consumer:
   packed(out/'view_peer.ko.gz',(work/'view_peer.ko').read_bytes());command('peer-disassembly',['objdump','-dr',work/'view_peer.o'])
  for label,result,extra in ([] if a.reuse_objects else [('deny',-22,[]),('allow',0,[]),('helper',-22,['-DUSE_HELPER']),('wrong-return',-22,['-DRETURN_TYPE=long'])]):
   command(label+'-build',['clang-18','-target','bpf','-g','-O2','-I',ROOT/'kernel/tools/lib','-I','/usr/include/x86_64-linux-gnu','-DSPLIT_RESULT='+str(result),*extra,'-c',HERE/'policy.bpf.c','-o',work/(label+'.o')])
   command(label+'-bytecode',['llvm-objdump-18','-dr',work/(label+'.o')])
  if a.reuse_objects:
   for label in ['deny','allow','helper','wrong-return']:
    (work/(label+'.o')).write_bytes(gzip.decompress((a.reuse_objects/(label+'.o.gz')).read_bytes()))
    command(label+'-bytecode',['llvm-objdump-18','-dr',work/(label+'.o')])
   packed(out/'reused-input.json.gz',json.dumps(dict(run=str(a.reuse_objects.resolve()),source=json.loads(gzip.decompress((a.reuse_objects/'source-input.json.gz').read_bytes())),scope='unchanged retained objects; every program is freshly loaded and verified')).encode())
  if a.source_bitcode:
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo'],text=True))
   command('source-tool-build',['clang++-18','-O2','-std=c++17',HERE/'source_policy.cpp',*flags,'-o',work/'source-policy'])
   command('source-extract',['llvm-extract-18','--func=special_mapping_split',a.source_bitcode.resolve(),'-o',work/'original-split.bc'])
   packed(out/'original-split.bc.gz',(work/'original-split.bc').read_bytes())
   command('source-package',[work/'source-policy',work/'original-split.bc','special_mapping_split',work/'source-deny.bc'])
   command('source-elf',['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.elf_plugin.resolve()),'-passes=ebpfos-component-elf,verify',work/'source-deny.bc','-o',work/'final-source-deny.bc'])
   command('source-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'final-source-deny.bc','-o',work/'deny.o'])
   command('deny-bytecode',['llvm-objdump-18','-dr',work/'deny.o'])
   packed(out/'source-deny.bc.gz',(work/'source-deny.bc').read_bytes())
   packed(out/'source-input.json.gz',json.dumps(dict(native_ir=str(a.source_bitcode.resolve()),native_ir_sha256=hashlib.sha256(a.source_bitcode.read_bytes()).hexdigest(),elf_plugin=str(a.elf_plugin.resolve()),elf_plugin_sha256=hashlib.sha256(a.elf_plugin.read_bytes()).hexdigest(),source_symbol='special_mapping_split',source_body_supplied_by_driver=False,compiler_rule='existing lowerAddressValueArguments',variant='allow version remains an intentional private-page policy change')).encode())
  manager_flags=['-DPP_VERIFIED_MANAGER']if a.verified_manager else[]
  if a.verified_manager:
   for name in ['view_manager.bpf.c','view_manager.h','manager_client.h']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
   for name in ['function_views.h','function_views.bpf.c','function_views_client.h']:packed(out/('rt-'+name+'.gz'),(ROOT/'experiments/rt-live'/name).read_bytes())
   command('manager-build',['clang-18','-target','bpf','-g','-O2','-I',ROOT/'kernel/tools/lib','-I','/usr/include/x86_64-linux-gnu','-c',HERE/'view_manager.bpf.c','-o',work/'view-manager.o'])
   command('manager-bytecode',['llvm-objdump-18','-dr',work/'view-manager.o'])
   packed(out/'view-manager.o.gz',(work/'view-manager.o').read_bytes())
   packed(out/'manager_controls.cpp.gz',(HERE/'manager_controls.cpp').read_bytes())
   command('manager-raw-build',['clang-18','-target','bpf','-g','-O2','-I',ROOT/'kernel/tools/lib','-I','/usr/include/x86_64-linux-gnu','-DPP_MANAGER_SECTION="raw_tp/sys_enter"','-c',HERE/'view_manager.bpf.c','-o',work/'view-manager-raw.o'])
   packed(out/'view-manager-raw.o.gz',(work/'view-manager-raw.o').read_bytes())
   command('manager-controls-build',['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'manager_controls.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'manager-controls'])
   packed(out/'manager-controls.gz',(work/'manager-controls').read_bytes())
  command('worker-build',['gcc','-O2','-static',HERE/('process_worker.c'if a.process_views else'worker.c'),'-o',work/'worker'])
  command('control-build',['clang++-18','-O2','-static',*manager_flags,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/('process_control.cpp'if a.process_views else'control.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'control'])
  if a.separate_consumer:
   command('boundary-build',['clang++-18','-O2','-static',*manager_flags,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'boundary_control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'boundary'])
   packed(out/'boundary.gz',(work/'boundary').read_bytes())
  if a.shared_objects:
   command('shared-worker-build',['gcc','-O2','-static',HERE/'shared_worker.c','-o',work/'shared-worker'])
   command('shared-control-build',['clang++-18','-O2','-static',*manager_flags,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'shared_control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'shared-control'])
   for name in ['shared-worker','shared-control']:packed(out/(name+'.gz'),(work/name).read_bytes())
  if a.ownership:
   command('ownership-build',['clang++-18','-O2','-static',*manager_flags,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'ownership_control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'ownership'])
   packed(out/'ownership.gz',(work/'ownership').read_bytes())
  for name in ['probe.ko','deny.o','allow.o','helper.o','wrong-return.o','worker','control']:packed(out/(name+'.gz'),(work/name).read_bytes())
  command('clang-version',['clang-18','--version']);command('gcc-version',['gcc','--version'])
  packed(out/'context.json.gz',json.dumps(dict(kernel_commit=subprocess.check_output(['git','-C',ROOT/'kernel','rev-parse','HEAD'],text=True).strip(),image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),contract_sha256=hashlib.sha256(contract.read_bytes()).hexdigest(),kernel_compile=(base/'include/generated/compile.h').read_text(),native_headers='b809cfaaf37b',scope=('inherited process function tables and private VMA split policies'if a.process_views else'private VMA split policies')+'; original may_split caller; RT cold function contract; no whole-image batch')).encode())
  sys.path.insert(0,str(ROOT/'experiments/rt-live'));from component_run import guest
  for arm in (['native','compiled']if a.arm=='all'else[a.arm]):
   launch='''btf_address=$(/bin/busybox awk '$3=="bpf_get_btf_vmlinux"{print "0x"$1}' /proc/kallsyms)
name_address=$(/bin/busybox awk '$3=="btf_name_by_offset"{print "0x"$1}' /proc/kallsyms)
/bin/busybox insmod /probe.ko btf_address="$btf_address" name_address="$name_address" > /output/module.log 2>&1
echo $? > /output/module.rc
/control '''+arm+''' > /output/cases.csv 2> /output/control.log
echo $? > /output/control.rc
/bin/busybox rmmod probe > /output/remove.log 2>&1
echo $? > /output/remove.rc
'''
   if a.shared_objects:launch=launch.replace('/bin/busybox rmmod probe','/shared-control '+arm+' > /output/shared.csv 2> /output/shared.log\necho $? > /output/shared.rc\n/bin/busybox rmmod probe')
   if a.ownership and arm=='compiled':launch=launch.replace('/bin/busybox rmmod probe','/ownership > /output/ownership.csv 2> /output/ownership.log\necho $? > /output/ownership.rc\n/bin/busybox rmmod probe')
   packed(out/(arm+'-launch.sh.gz'),launch.encode())
   files={name:work/name for name in ['probe.ko','control','worker','deny.o','allow.o','helper.o','wrong-return.o']}
   if a.process_views:files['process-worker']=work/'worker'
   if a.process_views:
    files['view_owner.ko']=work/'view_owner.ko'
    launch=launch.replace('/bin/busybox insmod /probe.ko','/bin/busybox insmod /view_owner.ko btf_address="$btf_address" name_address="$name_address" > /output/owner.log 2>&1\necho $? > /output/owner.rc\n/bin/busybox insmod /probe.ko')
   if a.shared_objects:
    for name in ['shared-control','shared-worker']:files[name]=work/name
   if a.ownership:files['ownership']=work/'ownership'
   if a.verified_manager:
    for name in ['view-manager.o','view-manager-raw.o','manager-controls']:files[name]=work/name
    if arm=='compiled':launch=launch.replace('/bin/busybox rmmod probe','/manager-controls > /output/manager-controls.csv 2> /output/manager-controls.log\necho $? > /output/manager-controls.rc\n/bin/busybox rmmod probe')
   if a.separate_consumer:
    files['view_peer.ko']=work/'view_peer.ko'
    files['boundary']=work/'boundary'
    launch=launch.replace('/bin/busybox insmod /probe.ko','/bin/busybox insmod /view_peer.ko > /output/peer.log 2>&1\necho $? > /output/peer.rc\n/bin/busybox insmod /probe.ko')
    launch+='\n/bin/busybox rmmod view_peer > /output/peer-remove.log 2>&1\necho $? > /output/peer-remove.rc\n'
    if arm=='compiled':launch=launch.replace('/bin/busybox rmmod probe','/boundary "$btf_address" "$name_address" > /output/boundary.csv 2> /output/boundary.log\necho $? > /output/boundary.rc\n/bin/busybox rmmod probe')
    packed(out/(arm+'-launch.sh.gz'),launch.encode())
   if a.process_views:
    launch+='\n/bin/busybox rmmod view_owner > /output/owner-remove.log 2>&1\necho $? > /output/owner-remove.rc\n'
   packed(out/(arm+'-launch.sh.gz'),launch.encode())
   guest(work/"guests"/out.name,out,image,files,launch,arm)
   for step in ['module','control','remove']+(['owner','owner-remove']if a.process_views else[])+(['peer','peer-remove']if a.separate_consumer else[]):
    rc=gzip.decompress((out/arm/(step+'.rc.gz')).read_bytes()).strip()
    if rc!=b'0':raise RuntimeError(arm+' '+step+' rc='+str(rc))
   if a.ownership and arm=='compiled':
    if gzip.decompress((out/arm/'ownership.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('ownership controls failed')
   if a.shared_objects:
    if gzip.decompress((out/arm/'shared.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('shared object controls failed')
   if a.separate_consumer and arm=='compiled':
    if gzip.decompress((out/arm/'boundary.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('producer/consumer reload controls failed')
   if a.verified_manager and arm=='compiled':
    if gzip.decompress((out/arm/'manager-controls.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('verified manager controls failed')
   print(arm+' KVM passed',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
