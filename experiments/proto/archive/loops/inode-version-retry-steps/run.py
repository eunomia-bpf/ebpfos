#!/usr/bin/env python3
"""Native conditional inode CAS retry steps; no whole-image batch."""
import argparse,base64,gzip,hashlib,io,json,shutil,subprocess,tarfile,time
from pathlib import Path

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / "tools"))
from kvm_guest import GuestProcess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
NATIVE=ROOT/'.build/kvm-test-kernel-x86_64'
HEADERS=ROOT/'results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz'
def packed(p,b):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout

def guest(out,w,image,files,launch,label):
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
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
 listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
 cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,capture_output=True,check=True)
 packed(out/(label+'-cpio.log.gz'),cpio.stderr);initrd=fs.parent/'initramfs.gz';packed(initrd,cpio.stdout)
 args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','1','-m','1024','-kernel',str(image),'-initrd',str(initrd),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 log_buf_len=4M init=/init','-nographic','-no-reboot']
 packed(out/(label+'-command.json.gz'),json.dumps(dict(argv=args,image_sha256=hashlib.sha256(image.read_bytes()).hexdigest())).encode())
 serial=fs.parent/'serial.log'
 with serial.open('wb') as stream:
  p=GuestProcess(args,stdout=stream,stderr=subprocess.STDOUT, timeout=240);start=time.monotonic()
  try:
      while p.poll() is None and time.monotonic()-start<240:
       with serial.open('rb') as f:f.seek(max(0,serial.stat().st_size-8192));tail=f.read()
       if b'PROTO_COMPLETE' in tail:break
       time.sleep(.5)
  finally:
      p.shutdown()
 raw=serial.read_bytes();packed(out/(label+'-serial.log.gz'),raw)
 if b'PROTO_COMPLETE' not in raw:raise RuntimeError(label+' guest incomplete')
 data=base64.b64decode(b''.join(raw.split(b'PROTO_RESULTS_BEGIN',1)[1].split(b'PROTO_RESULTS_END',1)[0].split()),validate=True)
 (out/(label+'-output.tar.gz')).write_bytes(data)
 with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:
  for m in t:
   if m.isfile():packed(out/label/(m.name.removeprefix('./')+'.gz'),t.extractfile(m).read())

def stock_load(out,w):
 # Two scalar-progress controls on the unchanged canonical stock verifier.
 canonical=Path('/workspaces/canonical/20261006-2d3e88d9f')
 command(out,['clang-18','--version'],'bpf-compiler')
 for i,defines in enumerate([['-DORIGINAL'],[]]):
  command(out,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*defines,HERE / 'progress.bpf.c','-c','-o',w/(str(i)+'.o')],str(i)+'-bpf-build')
  command(out,['llvm-objdump-18','-dr',w/(str(i)+'.o')],str(i)+'-bpf-disassembly')
 command(out,['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'load.cpp',canonical/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'loader'],'loader-build')
 import importlib.util
 spec=importlib.util.spec_from_file_location('load_transport',ROOT/'experiments/proto/atomic-or-retry-collapse/run.py'); transport=importlib.util.module_from_spec(spec); spec.loader.exec_module(transport)
 packed(out/'load-transport.py.gz',Path(spec.origin).read_bytes())
 members=transport.guest(out,w,ids=[0,1],label='stock-load')
 for name,data in members.items():packed(out/'loads'/(name+'.gz'),data)

def saved_wk_row(out):
 if (out/'wk-row.json.gz').exists():return
 with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as stream:
  for line in stream:
   row=json.loads(line)
   if row['function']=='inode_maybe_inc_iversion':
    packed(out/'wk-row.json.gz',json.dumps(row).encode());return
 raise RuntimeError('Selected historical WK row is absent')

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--load-only',action='store_true');a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=a.resume);w=out/'work';w.mkdir(exist_ok=a.resume)
 saved_wk_row(out)
 if a.load_only:
  for name in ['run.py','progress.bpf.c','load.cpp']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
  stock_load(out,w)
  with tarfile.open(out/'work.tar.gz','w:gz') as t:t.add(w,arcname='work')
  print('Stock-load correction complete',flush=True);return
 for name in ['probe.c','Makefile','run.py','progress.bpf.c','load.cpp']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 source=w/'source';source.mkdir(exist_ok=a.resume);
 if not a.resume:
  with tarfile.open(HEADERS,'r:gz') as t:t.extractall(source,filter='data')
 packed(out/'iversion.h.gz',(source/'include/linux/iversion.h').read_bytes())
 libfs=subprocess.check_output(['git','-C',ROOT/'kernel','show','b809cfaaf37b:fs/libfs.c'],text=True); begin=libfs.index('bool inode_maybe_inc_iversion('); end=libfs.index('EXPORT_SYMBOL(inode_maybe_inc_iversion);',begin)
 packed(out/'source-function.c.gz',libfs[begin:end].encode())
 packed(out/'header-input.json.gz',json.dumps(dict(path=str(HEADERS),source_revision='b809cfaaf37b')).encode())
 prepared=w/'prepared';prepared.mkdir(exist_ok=a.resume)
 for entry in NATIVE.iterdir():
  if entry.name in ('Makefile','source','include','.config'):continue
  if not (prepared/entry.name).is_symlink():(prepared/entry.name).symlink_to(entry)
 shutil.copytree(NATIVE/'include',prepared/'include',symlinks=True,dirs_exist_ok=True);shutil.copyfile(NATIVE/'.config',prepared/'.config');
 if not (prepared/'source').is_symlink():(prepared/'source').symlink_to(source)
 module=w/'module';module.mkdir(exist_ok=a.resume)
 for name in ['probe.c','Makefile']:shutil.copyfile(HERE/name,module/name)
 command(out,['gcc','--version'],'native-compiler')
 command(out,['make','-s','-C',source,'O='+str(prepared),'M='+str(module),'-j2','modules'],'module-build')
 packed(out/'probe.ko.gz',(module/'probe.ko').read_bytes())
 command(out,['objdump','-dr',module/'probe.o'],'module-disassembly')
 packed(out/'native-config.gz',(NATIVE/'.config').read_bytes());packed(out/'native-compile.h.gz',(NATIVE/'include/generated/compile.h').read_bytes())
 guest(out,w,NATIVE/'arch/x86/boot/bzImage',{'probe.ko':module/'probe.ko'},'/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1\necho $? > /output/insmod.rc\n/bin/busybox rmmod probe > /output/rmmod.log 2>&1\necho $? > /output/rmmod.rc','native')
 assert gzip.decompress((out/'native/insmod.rc.gz').read_bytes()).strip()==b'0'
 assert b'IVDONE,cases=1152,bad=0' in gzip.decompress((out/'native/kernel.log.gz').read_bytes())
 stock_load(out,w)
 with tarfile.open(out/'work.tar.gz','w:gz') as t:t.add(w,arcname='work')
 print('Native inode retry and stock progress guests complete; compressed raw:',out,flush=True)
if __name__=='__main__':main()
