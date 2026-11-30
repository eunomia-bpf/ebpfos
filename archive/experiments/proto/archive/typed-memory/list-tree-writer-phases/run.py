#!/usr/bin/env python3
"""One read-only writer census and one native KVM guest; no BPF batch."""
import argparse,gzip,json,shlex,shutil,subprocess,time
from pathlib import Path

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file()) / "tools"))
from kvm_guest import GuestProcess
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')

def packed(path,data):
    with gzip.open(path,'wb') as f:f.write(data)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--guest-label',default='guest');a=p.parse_args()
    out=a.out.resolve();out.mkdir(exist_ok=a.resume);work=out/'work';work.mkdir(exist_ok=a.resume)
    def command(argv,name,cwd=None,input=None):
        argv=list(map(str,argv));r=subprocess.run(argv,cwd=cwd,input=input,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        packed(out/(name+'.gz'),(json.dumps(dict(argv=argv,rc=r.returncode))+'\n').encode()+r.stdout)
        if r.returncode:raise RuntimeError(name+': '+r.stdout.decode()[-2000:])
        return r.stdout
    command(['clang-18','--version'],'compiler')
    if not (work/'probe').exists():
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis','bitwriter','transformutils','ipo']).decode())
        for name in ['census','native']:
            command(['clang++-18','-O2',*flags,'-std=c++17','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/(name+'.cpp'),CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/name],name+'-build-final')
        measured='import resource,subprocess,sys,time; t=time.monotonic(); p=subprocess.run(sys.argv[1:]); print("HOST_SECONDS",time.monotonic()-t,"HOST_PEAK_KIB",resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss); sys.exit(p.returncode)'
        command(['python3','-c',measured,work/'census',CANONICAL/'linked-ir.bc',CANONICAL/'vmlinux.btf',work/'writers.tsv',work/'coverage.tsv'],'census')
        for name in ['writers','coverage','writers.tsv.audit']:packed(out/(name+'.tsv.gz'),(work/(name+'.tsv')).read_bytes())
        command([work/'native',CANONICAL/'linked-ir.bc',work/'native.bc'],'native-extract')
        command(['llc-18','-filetype=obj',work/'native.bc','-o',work/'native.o'],'native-codegen')
        command(['llvm-nm-18','--undefined-only',work/'native.o'],'native-externs')
        command(['clang-18','-O2','-I',HERE/'headers','-c',HERE/'inline.c','-o',work/'inline.o'],'inline-build')
        command(['clang++-18','-O2','-std=c++17','-static','-I',HERE/'headers',HERE/'probe.cpp',work/'inline.o',work/'native.o','-o',work/'probe'],'probe-build')
        command(['clang++-18','-O2',*flags,'-std=c++17',HERE/'inspect.cpp','-o',work/'inspect'],'inspect-build')
        command([work/'inspect',CANONICAL/'linked-ir.bc'],'layout-counterexample')
    sources=out/'sources';sources.mkdir(exist_ok=True)
    for f in HERE.rglob('*'):
        if f.is_file() and '__pycache__' not in f.parts:
            dest=sources/(str(f.relative_to(HERE))+'.gz');dest.parent.mkdir(parents=True,exist_ok=True);packed(dest,f.read_bytes())
    fs=work/a.guest_label;fs.mkdir();(fs/'bin').mkdir()
    for name in ['proc','dev']:(fs/name).mkdir()
    shutil.copyfile('/bin/busybox',fs/'bin/busybox');(fs/'bin/busybox').chmod(0o755)
    shutil.copyfile(work/'probe',fs/'probe');(fs/'probe').chmod(0o755)
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox uname -a
/probe
echo PROBE_RC=$?
echo WRITER_DONE
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    cpio=command(['cpio','--null','-o','-H','newc','--quiet'],'initramfs',cwd=fs,input=listing)
    packed(work/'initramfs.gz',cpio)
    argv=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','1','-m','4096','-kernel',str(CANONICAL/'image.bzImage'),'-initrd',str(work/'initramfs.gz'),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
    serial=work/'serial.log'
    with serial.open('wb') as f:
        child=GuestProcess(argv,stdout=f,stderr=subprocess.STDOUT, timeout=180);start=time.monotonic()
        try:
            while child.poll() is None and time.monotonic()-start<180:
                with serial.open('rb') as s:s.seek(max(0,serial.stat().st_size-8192));tail=s.read()
                if b'WRITER_DONE' in tail:break
                time.sleep(.5)
        finally:
            child.shutdown()
    raw=serial.read_bytes();packed(out/'kvm.serial.gz',(json.dumps(dict(argv=argv,rc=child.returncode))+'\n').encode()+raw)
    if b'PROBE_RC=0' not in raw or b'CHECK failures=0 cases=36' not in raw:raise RuntimeError('native KVM control did not complete; retain serial')
    print('Native KVM control completed; extract.py produces the key CSVs.')

if __name__=='__main__':main()
