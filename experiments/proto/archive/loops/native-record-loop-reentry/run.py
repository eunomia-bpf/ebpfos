#!/usr/bin/env python3
"""Build and execute the native continuation fixture in one stock KVM guest."""
import argparse
import gzip
import importlib.util
import json
import shutil
import subprocess
import tarfile
import time
from pathlib import Path
from extract import extract

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / "tools"))
from kvm_guest import GuestProcess
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wk_transport',ROOT/'experiments/wk-whole-kernel/run.py')
wk=importlib.util.module_from_spec(spec);spec.loader.exec_module(wk)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--retry-guest',action='store_true');args=parser.parse_args()
    out=args.out.resolve()
    if args.retry_guest:
        # Keep the failed boot, its exact initramfs, executable and initial orchestration.
        for name in ['kvm-serial.txt.gz','derived-work.tar.gz','run.py.gz','initramfs-build.gz']:
            (out/('first-'+name)).write_bytes((out/name).read_bytes())
    else:out.mkdir(parents=True,exist_ok=False)
    work=out/'work';work.mkdir(exist_ok=args.retry_guest)
    def invoke(argv,name):
        rc,text=wk.invoke(argv,out/(name+'.gz'))
        if rc:raise RuntimeError(text)
        return text
    if not args.retry_guest:
        for name in ['shared.h','work.c','bodies.c','bench.cpp','run.py','extract.py']:
            wk.packed(out/(name+'.gz'),(HERE/name).read_bytes())
        invoke(['clang-18','--version'],'compiler')
        invoke(['clang-18','-O2','-g','-DNATIVE','-DPREFIX=','-DSTYLE=0','-c',HERE / 'bodies.c','-o',work/'bodies.o'],'bodies-build')
        flags=['-O2','-g','-fno-jump-tables','-fno-strict-overflow']
        invoke(['clang-18',*flags,'-c',HERE / 'work.c','-o',work/'work.o'],'work-build')
        invoke(['clang-18',*flags,'-S','-emit-llvm',HERE / 'work.c','-o','-'],'work-optimized-ir')
        invoke(['clang++-18','-O2','-g','-static',HERE / 'bench.cpp',work/'work.o',work/'bodies.o','-o',work/'bench'],'harness-build')
        invoke(['nm','-S','--defined-only','--radix=d',work/'bench'],'native-symbols')
        for symbol in ['record','run_full',*[f'{prefix}{n}' for prefix in ['step','run_step'] for n in [1,4,16,40]],*[f'rec{i}' for i in range(8)]]:
            invoke(['objdump','-d','--disassemble='+symbol,work/'bench'],'native-'+symbol)
        wk.packed(out/'bench.gz',(work/'bench').read_bytes())
    else:wk.packed(out/'run.py.gz',(HERE / 'run.py').read_bytes())
    fs=work/'fs'
    for directory in ['bin','dev','proc']:(fs/directory).mkdir(parents=True,exist_ok=args.retry_guest)
    shutil.copyfile('/bin/busybox',fs/'bin/busybox');(fs/'bin/busybox').chmod(0o755)
    shutil.copyfile(work/'bench',fs/'bench');(fs/'bench').chmod(0o755)
    (fs/'init').write_text('''#!/bin/busybox sh
export PATH=/bin
/bin/busybox --install -s /bin
mount -t devtmpfs devtmpfs /dev
mount -t proc proc /proc
uname -a
cat /proc/cpuinfo
echo PROTO_OUTPUT_BEGIN
/bench
echo PROTO_RC=$?
echo PROTO_OUTPUT_END
echo PROTO_COMPLETE
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    (work/'initramfs.gz').write_bytes(gzip.compress(cpio.stdout,compresslevel=1));wk.packed(out/'initramfs-build.gz',cpio.stderr)
    argv=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','1','-m','2048','-kernel',str(wk.CANONICAL/'image.bzImage'),'-initrd',str(work/'initramfs.gz'),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
    serial=work/'serial.txt'
    with serial.open('wb') as stream:
        guest=GuestProcess(argv,stdout=stream,stderr=subprocess.STDOUT, timeout=300);deadline=time.monotonic()+300
        try:
            while time.monotonic()<deadline:
                with serial.open('rb') as source:
                    source.seek(max(0,serial.stat().st_size-4096));tail=source.read()
                if b'PROTO_COMPLETE' in tail or guest.poll() is not None:break
                time.sleep(.2)
        finally:
            guest.shutdown()
    raw=serial.read_text(errors='replace')
    wk.packed(out/'kvm-serial.txt.gz',(json.dumps(dict(argv=argv,qemu_rc=guest.returncode))+'\n'+raw).encode())
    with tarfile.open(out/'derived-work.tar.gz','w:gz',compresslevel=6) as archive:archive.add(work,arcname='work')
    if 'PROTO_COMPLETE' not in raw or 'PROTO_RC=0' not in raw:raise RuntimeError('guest incomplete or failed: '+raw[-2000:])
    output=raw.split('PROTO_OUTPUT_BEGIN',1)[1].split('PROTO_OUTPUT_END',1)[0]
    wk.packed(out/'measurements.txt.gz',output.encode())
    extract(out,None)

if __name__=='__main__':main()
