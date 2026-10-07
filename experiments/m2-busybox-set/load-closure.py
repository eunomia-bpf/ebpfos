#!/usr/bin/env python3
"""Load a recorded closure object in matching-image KVM; no code generation."""
import argparse
import base64
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import time
from canonical import selection

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument('--archive',type=Path)
    source.add_argument('--object',type=Path,help='completed compiler object; copied before loading')
    p.add_argument('--object-member')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--guest-memory',default='3072')
    p.add_argument('--build',type=Path,default=ROOT/'.build/m2-closure-load')
    args=p.parse_args(); run=args.out.resolve(); run.mkdir(parents=True,exist_ok=True)
    manifest,_=selection()
    build=args.build.resolve(); build.mkdir(parents=True,exist_ok=True)
    if args.archive:
        if not args.object_member:p.error('--object-member required with --archive')
        with tarfile.open(args.archive) as archive:
            (run/'closure.o').write_bytes(archive.extractfile(args.object_member).read())
    else:shutil.copyfile(args.object,run/'closure.o')
    commands=[]
    def command(label,argv,**kwargs):
        argv=[str(v) for v in argv]; commands.append({'label':label,'argv':argv})
        (run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        with (run/(label+'.log')).open('w') as log:
            subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True,**kwargs)
    command('build-loader',['cc','-O2','-static','-I',ROOT/'kernel/tools/lib',
        '-I',ROOT/'kernel/tools/include',HERE/'closure-load.c',manifest['libbpf_static'],
        '-lelf','-lz','-lzstd','-o',build/'loader'])
    fs=build/'rootfs'
    if fs.exists(): shutil.rmtree(fs)
    for path in ['bin','dev','proc','sys']: (fs/path).mkdir(parents=True,exist_ok=True)
    shutil.copy2('/bin/busybox',fs/'bin/busybox')
    shutil.copy2(build/'loader',fs/'loader')
    shutil.copy2(run/'closure.o',fs/'closure.o')
    init=fs/'init'
    init.write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox uname -a
echo M2_CPUS=$(/bin/busybox nproc)
/loader /closure.o
status=$?
echo VERIFIER_BEGIN
/bin/busybox gzip -c /verifier.log | /bin/busybox base64
echo VERIFIER_END
echo M2_LOAD_RC=$status
while true; do /bin/busybox sleep 60; done
'''); init.chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,
        input=listing,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
    with (build/'initramfs.gz').open('wb') as out:
        subprocess.run(['gzip','-1'],input=cpio,stdout=out,check=True)
    argv=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4',
        '-m',args.guest_memory,'-kernel',manifest['image'],'-initrd',str(build/'initramfs.gz'),
        '-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
    commands.append({'label':'load-kvm','argv':argv})
    (run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    (run/'canonical.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with (run/'load-kvm.log').open('w') as log:
        process=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+120
        try:
            while process.poll() is None and time.monotonic()<deadline:
                if 'M2_LOAD_RC=' in (run/'load-kvm.log').read_text(): break
                time.sleep(.2)
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: process.kill(); process.wait()
    text=(run/'load-kvm.log').read_text()
    if 'VERIFIER_BEGIN' in text and 'VERIFIER_END' in text:
        encoded=text.split('VERIFIER_BEGIN',1)[1].split('VERIFIER_END',1)[0]
        (run/'stock-verifier.log').write_bytes(gzip.decompress(base64.b64decode(encoded)))
    if 'M2_CPUS=4' not in text or 'M2_LOAD_RC=0' not in text or 'LOAD_COMPLETE' not in text:
        raise SystemExit('canonical KVM closure admission did not complete; raw failures retained')
    bodies={}
    for line in text.splitlines():
        if line.startswith('VERIFIED_BODY '):
            _,program,body,_=line.split(); bodies.setdefault(program,[]).append(body)
    (run/'verified-bodies.json').write_text(json.dumps(bodies,indent=2)+'\n')
    shutil.copy2(HERE/'closure-load.c',run/'closure-load.c')
    shutil.copy2(Path(__file__),run/Path(__file__).name)
    shutil.rmtree(fs); (build/'initramfs.gz').unlink()
    print(json.dumps({'canonical':manifest['cohort'],'verified_program_bodies':bodies}))


if __name__=='__main__': main()
