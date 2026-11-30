#!/usr/bin/env python3
"""Native GS-origin measurements and eight small landed-rule loads."""
import argparse,base64,gzip,hashlib,io,json,shutil,subprocess,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
sys.path.insert(0,str(ROOT/'tools'))
from kvm_guest import GuestProcess
NATIVE=ROOT/'.build/kvm-test-kernel-x86_64'
L1=ROOT/'.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage'
HEADERS=ROOT/'results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz'
def packed(p,b):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout

def guest(out,w,image,files,launch,label,*,timeout=240):
 fs=w/(label+'-guest/fs');fs.mkdir(parents=True)
 for name in ['bin','dev','proc','sys','output']:(fs/name).mkdir()
 shutil.copyfile('/bin/busybox',fs/'bin/busybox');(fs/'bin/busybox').chmod(0o755)
 for name,source in files.items():shutil.copyfile(source,fs/name);(fs/name).chmod(0o755)
 (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/bin/busybox dmesg -n 1
'''+launch+'''
/bin/busybox dmesg > /output/kernel.log
/bin/busybox cat /proc/cpuinfo > /output/cpuinfo
/bin/busybox cat /proc/version > /output/version
echo PROTO_RESULTS_BEGIN
/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64
echo PROTO_RESULTS_END
echo PROTO_COMPLETE
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
 listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
 cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,capture_output=True,check=True)
 packed(out/(label+'-cpio.log.gz'),cpio.stderr);initrd=fs.parent/'initramfs.gz';packed(initrd,cpio.stdout)
 args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','1024','-kernel',str(image),'-initrd',str(initrd),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
 packed(out/(label+'-command.json.gz'),json.dumps(dict(argv=args,image_sha256=hashlib.sha256(image.read_bytes()).hexdigest())).encode())
 serial=fs.parent/'serial.log'
 with serial.open('wb') as stream:
  p=GuestProcess(args,timeout=timeout,stdout=stream,stderr=subprocess.STDOUT);start=time.monotonic()
  packed(out/(label+'-owned-command.json.gz'),json.dumps(dict(argv=p.args)).encode())
  try:
   while p.poll() is None and time.monotonic()-start<timeout:
    with serial.open('rb') as f:f.seek(max(0,serial.stat().st_size-8192));tail=f.read()
    if b'PROTO_COMPLETE' in tail:break
    time.sleep(.5)
   p.shutdown(grace=5)
  finally:
   if p.poll() is None:p.kill();p.wait(timeout=10)
  packed(out/(label+'-host-guest.json.gz'),json.dumps(dict(returncode=p.returncode,host_reclaimed=p.host_reclaimed)).encode())
 raw=serial.read_bytes();packed(out/(label+'-serial.log.gz'),raw)
 if b'PROTO_COMPLETE' not in raw:raise RuntimeError(label+' guest incomplete')
 data=base64.b64decode(b''.join(raw.split(b'PROTO_RESULTS_BEGIN',1)[1].split(b'PROTO_RESULTS_END',1)[0].split()),validate=True)
 (out/(label+'-output.tar.gz')).write_bytes(data)
 with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:
  for m in t:
   if m.isfile():packed(out/label/(m.name.removeprefix('./')+'.gz'),t.extractfile(m).read())

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=a.resume);w=out/'work';w.mkdir(exist_ok=a.resume)
 for name in ['probe.c','Makefile','typing.cpp','run.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 source=w/'source';source.mkdir();
 with tarfile.open(HEADERS,'r:gz') as t:t.extractall(source,filter='data')
 packed(out/'header-input.json.gz',json.dumps(dict(path=str(HEADERS),source_revision='b809cfaaf37b')).encode())
 prepared=w/'prepared';prepared.mkdir()
 for entry in NATIVE.iterdir():
  if entry.name in ('Makefile','source','include','.config'):continue
  (prepared/entry.name).symlink_to(entry)
 shutil.copytree(NATIVE/'include',prepared/'include',symlinks=True);shutil.copyfile(NATIVE/'.config',prepared/'.config');(prepared/'source').symlink_to(source)
 module=w/'module';module.mkdir()
 for name in ['probe.c','Makefile']:shutil.copyfile(HERE/name,module/name)
 command(out,['gcc','--version'],'native-compiler')
 command(out,['make','-s','-C',source,'O='+str(prepared),'M='+str(module),'-j2','modules'],'module-build')
 packed(out/'probe.ko.gz',(module/'probe.ko').read_bytes())
 command(out,['objdump','-dr',module/'probe.o'],'module-disassembly')
 packed(out/'native-config.gz',(NATIVE/'.config').read_bytes());packed(out/'native-compile.h.gz',(NATIVE/'include/generated/compile.h').read_bytes())
 guest(out,w,NATIVE/'arch/x86/boot/bzImage',{'probe.ko':module/'probe.ko'},'/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1\necho $? > /output/insmod.rc\n/bin/busybox rmmod probe > /output/rmmod.log 2>&1\necho $? > /output/rmmod.rc','native')
 command(out,['clang++-18','--version'],'typing-compiler')
 command(out,['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/include/uapi',HERE / 'typing.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'typing'],'typing-build')
 packed(out/'typing.gz',(w/'typing').read_bytes())
 guest(out,w,L1,{'typing':w/'typing'},'/typing > /output/typing.log 2>&1\necho $? > /output/typing.rc','landed')
 guest(out,w,L1,{'typing':w/'typing'},'/typing --bounds > /output/typing.log 2>&1\necho $? > /output/typing.rc','bounds')
 with tarfile.open(out/'work.tar.gz','w:gz') as t:t.add(w,arcname='work')
 print('Native and two landed-rule KVM guests complete; compressed raw:',out,flush=True)
if __name__=='__main__':main()
