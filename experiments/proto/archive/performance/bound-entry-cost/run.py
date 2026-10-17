#!/usr/bin/env python3
"""Focused same-image timing and bound-entry tests; no whole-image batch."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,os,resource,shlex,shutil,subprocess,tarfile,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
OLD=ROOT/'results/rt-busybox-random-link-20261015-02'
IMAGE=ROOT/'.build/rt-live-20261015-01/image/arch/x86/boot/bzImage'
CANON=Path('/workspaces/canonical/20261006-2d3e88d9f')
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','attribute','oracle','activation-build','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 attempts=out/'attempts';attempts.mkdir(exist_ok=True);receipt=attempts/(str(len(list(attempts.iterdir()))+1).zfill(2)+'-'+a.stage);receipt.mkdir()
 for path in HERE.iterdir():
  if path.is_file():pack(receipt/(path.name+'.gz'),path.read_bytes())
 def command(label,args,input=None):
  args=list(map(str,args));r=subprocess.run(args,input=input,capture_output=True);pack(receipt/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 try:
  if a.stage=='build':
   for name in ['random-source.bc','random-words.o']:(w/name).write_bytes(gzip.decompress((OLD/(name+'.gz')).read_bytes()));pack(out/(name+'.gz'),(w/name).read_bytes())
   (w/'actual.o').write_bytes(gzip.decompress((OLD/'component19.o.gz').read_bytes()));pack(out/'actual.o.gz',(w/'actual.o').read_bytes())
   (w/'full.ll').write_bytes(gzip.decompress((OLD/'component19.ll.gz').read_bytes()));command('full-as',['llvm-as-18',w/'full.ll','-o',w/'full.bc'])
   flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','linker','transformutils']).decode())
   command('shape',['clang++-18','-O2',*flags,'-std=c++17',HERE/'shape.cpp','-o',w/'shape'])
   for mode in range(6):
    stem='mode'+str(mode);command(stem+'-root',['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-DMODE='+str(mode),'-emit-llvm','-c',HERE/'bench.c','-o',w/(stem+'-root.bc')]);command(stem+'-shape',[w/'shape',w/(stem+'-root.bc'),w/('full.bc' if mode==4 else 'random-source.bc'),mode,w/(stem+'-shape.bc')]);command(stem+'-opt',['opt-18','-passes=default<O2>,globaldce,verify',w/(stem+'-shape.bc'),'-o',w/(stem+'.bc')]);command(stem+'-emit',['llc-18','-mcpu=v3','-mtriple=bpf','-filetype=obj',w/(stem+'.bc'),'-o',w/(stem+'.o')]);pack(out/(stem+'.o.gz'),(w/(stem+'.o')).read_bytes());pack(out/(stem+'.ll.gz'),command(stem+'-ir',['llvm-dis-18',w/(stem+'.bc'),'-o','-']))
   inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu'];command('control',['clang++-18','-O2','-static',*inc,HERE/'control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control']);pack(out/'control.gz',(w/'control').read_bytes());print('built',flush=True);return
  if a.stage=='activation-build':
   for gen in (1,2):
    for held in (0,1):
     stem=f'entry-{gen}-{held}';command(stem,['clang-18','-target','bpf','-O2','-g','-DGENERATION='+str(gen),'-DHELD='+str(held),'-c',HERE/'entry.bpf.c','-o',w/(stem+'.o')]);pack(out/(stem+'.o.gz'),(w/(stem+'.o')).read_bytes())
   module=w/'module';module.mkdir(exist_ok=True)
   for name in ['activation.c','activation.h']:shutil.copyfile(HERE/name,module/name)
   (module/'Makefile').write_text('obj-m += activation.o\n')
   command('module',['make','-C',ROOT/'kernel','O='+str(ROOT/'.build/kvm-test-kernel-x86_64'),'M='+str(module),'-j2','modules']);pack(out/'activation.ko.gz',(module/'activation.ko').read_bytes());pack(out/'activation-disassembly.log.gz',command('disassembly',['objdump','-drw',module/'activation.o']))
   inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu'];command('activation-control',['clang++-18','-O2','-static','-pthread',*inc,HERE/'activation_control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'activation-control']);pack(out/'activation-control.gz',(w/'activation-control').read_bytes());print('activation built',flush=True);return
  path=HERE / '../../native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  if a.stage in ('attribute','oracle'):
   # One vCPU avoids the observed inter-CPU TSC skew. Select and record both
   # stock clock sources in each guest; do not assert that TSC is reliable.
   source=path.read_text().replace("'-smp','4'","'-smp','1'");exec(compile(source,str(path),'exec'),transport.__dict__)
   # RT retired its build concurrently. Read the retained exact image into an
   # anonymous memory descriptor; never create another disk image or BTF copy.
   image=IMAGE;image_fd=None
   if not image.exists():
    archive=ROOT/'results/rt-random-native-image-20261015-02/retained-images-and-native-objects.tar.gz'
    with tarfile.open(archive) as t:content=t.extractfile('image-fixed/arch/x86/boot/bzImage').read()
    image_fd=os.memfd_create('px2-existing-rt-image');os.write(image_fd,content);image=Path('/proc')/str(os.getpid())/'fd'/str(image_fd)
   files={'control':w/'control','random-words.o':w/'random-words.o','actual.o':w/'actual.o'}|{'mode'+str(i)+'.o':w/('mode'+str(i)+'.o') for i in range(6)}
   identity=hashlib.sha256(image.read_bytes()).hexdigest()
   if identity!='ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134':raise RuntimeError('not the retained RT execution image')
   pack(out/(a.stage+'-image.json.gz'),json.dumps(dict(original_path=str(IMAGE),sha256=identity,same_as_rt=True,anonymous_memory=image_fd is not None,vcpus=1,clocks=['tsc','hpet'])).encode());transport.guest(out,w,image,files,'/control '+('oracle' if a.stage=='oracle' else '')+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc',receipt.name)
   if image_fd is not None:os.close(image_fd)
   if gzip.decompress((out/receipt.name/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('guest control failed')
   shutil.copytree(out/receipt.name,out/a.stage,dirs_exist_ok=True);print(a.stage+' KVM complete',flush=True)
  elif a.stage in ('native','compiled'):
   image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files={'control':w/'activation-control','activation.ko':w/'module/activation.ko'}|{f'entry-{g}-{h}.o':w/f'entry-{g}-{h}.o' for g in (1,2) for h in (0,1)}
   launch='enter=$(/bin/busybox awk \'$3=="__bpf_prog_enter_recur"{print "0x"$1}\' /proc/kallsyms)\nexit=$(/bin/busybox awk \'$3=="__bpf_prog_exit_recur"{print "0x"$1}\' /proc/kallsyms)\n/bin/busybox insmod /activation.ko enter_address="$enter" exit_address="$exit" > /output/module.log 2>&1\necho $? > /output/module.rc\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\nunload=1\nfor attempt in 1 2 3 4 5 6 7 8 9 10; do /bin/busybox rmmod activation >> /output/unload.log 2>&1; unload=$?; [ "$unload" = 0 ] && break; /bin/busybox sleep 0.2; done\necho "$unload" > /output/unload.rc\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clocksource'
   transport.guest(out,w,image,files,launch,receipt.name)
   for name in ('module','control','unload'):
    if gzip.decompress((out/receipt.name/(name+'.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(name+' guest failure')
   shutil.copytree(out/receipt.name,out/a.stage,dirs_exist_ok=True);print(a.stage+' activation KVM complete',flush=True)
 except BaseException:pack(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
