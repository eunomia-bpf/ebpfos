#!/usr/bin/env python3
"""Outer timing of one real replacement, with a separate native guest."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,os,resource,shlex,subprocess,tarfile,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
OLD=ROOT/'results/rt-busybox-random-link-20261015-02'
def packed(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--stage',required=True,choices=['build','compiled','native']);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);label=f'{len(list(attempts.iterdir()))+1:02}-{a.stage}';receipt=attempts/label;receipt.mkdir()
 for path in HERE.iterdir():
  if path.is_file():packed(receipt/(path.name+'.gz'),path.read_bytes())
 def command(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(receipt/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 try:
  if a.stage=='build':
   inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu']
   command('probe',['clang-18','-target','bpf','-O2','-g',*inc,'-c',HERE/'outer.bpf.c','-o',w/'outer.o'])
   (w/'source.bc').write_bytes(gzip.decompress((OLD/'random-source.bc.gz').read_bytes()));(w/'actual.o').write_bytes(gzip.decompress((OLD/'component19.o.gz').read_bytes()))
   flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','linker','transformutils']).decode())
   command('shape-build',['clang++-18','-O2',*flags,'-std=c++17',HERE / '../bound-entry-cost/shape.cpp','-o',w/'shape'])
   command('bare-root',['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-emit-llvm','-c',HERE/'bare.c','-o',w/'root.bc'])
   command('shape',[w/'shape',w/'root.bc',w/'source.bc','3',w/'shape.bc']);command('opt',['opt-18','-passes=default<O2>,globaldce,verify',w/'shape.bc','-o',w/'bare.bc']);command('emit',['llc-18','-mcpu=v3','-mtriple=bpf','-filetype=obj',w/'bare.bc','-o',w/'bare.o'])
   packed(out/'bare.ll.gz',command('ir',['llvm-dis-18',w/'bare.bc','-o','-']))
   command('control',['clang++-18','-O2','-static',*inc,HERE/'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'])
   for name in ['outer.o','bare.o','actual.o','control']:packed(out/(name+'.gz'),(w/name).read_bytes())
   print('built',flush=True);return
  helper=HERE / '../../native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('outer_transport',helper);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);exec(compile(helper.read_text().replace("'-smp','4'","'-smp','1'"),str(helper),'exec'),transport.__dict__)
  image=ROOT/'.build/rt-live-20261015-01/image/arch/x86/boot/bzImage';image_fd=None
  if not image.exists():
   with tarfile.open(ROOT/'results/rt-random-native-image-20261015-02/retained-images-and-native-objects.tar.gz') as t:content=t.extractfile('image-fixed/arch/x86/boot/bzImage').read()
   image_fd=os.memfd_create('px2-existing-rt-image');os.write(image_fd,content);image=Path('/proc')/str(os.getpid())/'fd'/str(image_fd)
  identity=hashlib.sha256(image.read_bytes()).hexdigest()
  if identity!='ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134':raise RuntimeError('not the original RT image')
  packed(receipt/'image.json.gz',json.dumps(dict(sha256=identity,vcpus=1,clock='tsc',anonymous_memory=image_fd is not None)).encode())
  launch='/bin/busybox mkdir -p /sys/kernel/debug /sys/kernel/tracing\n/bin/busybox mount -t debugfs debugfs /sys/kernel/debug\n/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing\n/bin/busybox ls /sys/bus/event_source/devices > /output/event-sources\n/bin/busybox ls /sys/kernel/tracing > /output/tracefs-files\n/control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n/bin/busybox cat /sys/kernel/debug/kprobes/list > /output/kprobes.list\n/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock'
  transport.guest(out,w,image,{n:w/n for n in ['control','actual.o','bare.o','outer.o']},launch,label)
  if image_fd is not None:os.close(image_fd)
  if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('guest failed')
  print(label+' KVM complete',flush=True)
 except BaseException:packed(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
