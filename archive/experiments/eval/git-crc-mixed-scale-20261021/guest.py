#!/usr/bin/env python3
"""Run and retain the canonical KVM guest with eight vCPUs."""
import argparse,base64,gzip,hashlib,io,json,shutil,subprocess,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
sys.path.insert(0,str(ROOT/'tools'))
from kvm_guest import GuestProcess
def packed(p,b):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def guest(out,w,image,files,launch,label,*,timeout=240,cpus=8,memory_mb=2048):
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
 args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp',str(cpus),'-m',str(memory_mb),'-kernel',str(image),'-initrd',str(initrd),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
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
