#!/usr/bin/env python3
"""One archived timer body, three code shapes and actual stock KVM loads."""
import argparse,base64,csv,gzip,io,json,os,shlex,shutil,subprocess,tarfile,time
from pathlib import Path

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / "tools"))
from kvm_guest import GuestProcess
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')

def packed(p,b):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))

def invoke(out,args,name):
    args=list(map(str,args));p=subprocess.run(args,capture_output=True)
    packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
    return p.stdout

def guest(out,w,ids=(0,1,2),execute=None,objects=None,label="",image=None):
    prefix=label+"-" if label else ""
    objects=objects or w
    fs=w/'guest/fs';fs.mkdir(parents=True)
    for name in ['bin','dev','proc','objects','output']:(fs/name).mkdir()
    for src,dst in [(Path('/bin/busybox'),fs/'bin/busybox'),(execute or w/'loader',fs/'loader')]:
        shutil.copyfile(src,dst);dst.chmod(0o755)
    for i in ids:shutil.copyfile(objects/f'{i}.o',fs/'objects'/f'{i}.o')
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox uname -a
for i in IDS; do
 LOADCMD
done
echo PROTO_RESULTS_BEGIN
/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64
echo PROTO_RESULTS_END
echo PROTO_COMPLETE
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
'''.replace('IDS',' '.join(map(str,ids))).replace('LOADCMD', '/loader /objects/$i.o > /output/$i.csv 2> /output/$i.libbpf; echo $? > /output/$i.rc' if execute else '/loader /objects/$i.o /output/$i > /output/$i.libbpf 2>&1'));(fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,capture_output=True,check=True)
    packed(out/(prefix+'cpio.log.gz'),cpio.stderr);packed(w/'guest/initramfs.gz',cpio.stdout)
    args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','1','-m','4096','-kernel',str(image or CANONICAL/'image.bzImage'),'-initrd',str(w/'guest/initramfs.gz'),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
    packed(out/(prefix+'qemu-command.json.gz'),json.dumps(args).encode())
    serial=w/'guest/serial.log'
    with serial.open('wb') as stream:
        p=GuestProcess(args,stdout=stream,stderr=subprocess.STDOUT, timeout=1200);start=time.monotonic()
        try:
            while p.poll() is None and time.monotonic()-start < 1200:
                with serial.open('rb') as reader:
                    reader.seek(max(0,serial.stat().st_size-8192));tail=reader.read()
                if b'PROTO_COMPLETE' in tail:break
                time.sleep(.5)
        finally:
            p.shutdown()
    raw=serial.read_bytes();packed(out/(prefix+'serial.log.gz'),raw)
    if b'PROTO_COMPLETE' not in raw:raise RuntimeError('KVM transport incomplete')
    data=base64.b64decode(b''.join(raw.split(b'PROTO_RESULTS_BEGIN',1)[1].split(b'PROTO_RESULTS_END',1)[0].split()),validate=True)
    (out/(prefix+'guest-output.tar.gz')).write_bytes(data)
    # Decode every member, keeping the compressed archive as primary evidence.
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
        return {m.name.removeprefix('./'):archive.extractfile(m).read() for m in archive if m.isfile()}

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
    out=a.out.resolve();out.mkdir(exist_ok=a.resume);w=out/'work';w.mkdir(exist_ok=a.resume)
    with tarfile.open(ROOT/'results/u-bit-iteration-20261010.tar.gz','r:gz') as archive:
        b=archive.extractfile('u-bit-iteration-20261010/payload/baseline/types.bc').read()
    packed(out/'baseline.bc.gz',b);(w/'baseline.bc').write_bytes(b)
    for name in ['run.py','unfold.cpp']:
        packed(out/(name+'.gz'),(HERE/name).read_bytes())
    invoke(out,['clang++-18','--version'],'compiler')
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','analysis','transformutils'],text=True))
    invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'unfold.cpp','-o',w/'unfold'],'unfold-build-final')
    invoke(out,[w/'unfold',w/'baseline.bc','hrtimer_bases_first','32',w/'unfold.bc'],'unfold')
    # Only CFG/SSA cleanup follows cloning; no O2 loop rerolling.
    invoke(out,['opt-18','-passes=function(instcombine,simplifycfg),verify',w/'unfold.bc','-o',w/'unfold-clean.bc'],'cleanup')
    loader=ROOT/'experiments/proto/archive/loops/core-verifier-loop-cuts/load.cpp'
    packed(out/'load.cpp.gz',loader.read_bytes())
    invoke(out,['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',loader,CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'loader'],'loader-build')
    for i,variant in enumerate(['baseline','unfold','unfold-clean']):
        invoke(out,['opt-18','-passes=verify',w/(variant+'.bc'),'-disable-output'],variant+'-verify')
        packed(out/(variant+'.ll.gz'),invoke(out,['llvm-dis-18',w/(variant+'.bc'),'-o','-'],variant+'-ir'))
        invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/(variant+'.bc'),'-o',w/f'{i}.o'],variant+'-codegen')
        packed(out/(variant+'.o.gz'),(w/f'{i}.o').read_bytes())
        invoke(out,['llvm-objdump-18','-dr',w/f'{i}.o'],variant+'-disassembly')
        invoke(out,['llvm-readobj-18','--stack-sizes',w/f'{i}.o'],variant+'-stack')
        invoke(out,['llvm-readelf-18','--symbols','--wide',w/f'{i}.o'],variant+'-symbols')
    members=guest(out,w)
    for n,b in members.items():packed(out/'loads'/(n+'.gz'),b)
    with tarfile.open(out/'work.tar.gz','w:gz') as archive:archive.add(w,arcname='work')
    print('KVM complete; compressed raw:',out,flush=True)
if __name__=='__main__':main()
