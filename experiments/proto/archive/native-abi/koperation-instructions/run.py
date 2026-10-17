#!/usr/bin/env python3
"""Instruction costs in a tiny ring-0 KVM guest; typing in a Linux KVM guest."""
import argparse, gzip, json, os, re, shutil, statistics, subprocess, tempfile, time
from pathlib import Path

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / "tools"))
from kvm_guest import GuestProcess
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
HERE=Path(__file__).resolve().parent

def linux_guest(out, image, files, launch, append='', cpus=4):
    """Run only the supplied small probe. Image is always read in place."""
    with tempfile.TemporaryDirectory(prefix='px3-',dir=out) as tmp:
        work=Path(tmp);fs=work/'fs'
        for directory in ('bin','dev','proc','sys'): (fs/directory).mkdir(parents=True)
        shutil.copy2('/bin/busybox',fs/'bin/busybox')
        for name,source in files.items(): shutil.copy2(source,fs/name)
        (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
'''+launch+'''
status=$?
echo PX3_EXIT=$status
echo LOGS_BEGIN
/bin/busybox tar -cf - /*.log 2>/dev/null | /bin/busybox gzip -c | /bin/busybox base64
echo LOGS_END
/bin/busybox poweroff -f
''')
        (fs/'init').chmod(0o755)
        listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
        archive=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],input=listing,cwd=fs,capture_output=True,check=True).stdout
        initrd=work/'initrd.gz';initrd.write_bytes(gzip.compress(archive,compresslevel=1))
        argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp',cpus,'-m','512','-kernel',image,'-initrd',initrd,'-append','console=ttyS0 loglevel=6 panic=-1 kunit.enable=0 init=/init '+append,'-nographic','-no-reboot']))
        (out/'linux-command.json').write_text(json.dumps(argv,indent=2)+'\n')
        log=work/'console'
        with log.open('wb') as f:
            process=GuestProcess(argv,stdout=f,stderr=subprocess.STDOUT, timeout=150)
            try:
                deadline=time.monotonic()+150
                while process.poll() is None and time.monotonic()<deadline:
                    if b'LOGS_END' in log.read_bytes(): break
                    time.sleep(.2)
            finally:
                process.shutdown()
                raw=log.read_bytes();(out/'linux-console.log.gz').write_bytes(gzip.compress(raw))
        text=raw.decode(errors='replace')
        if 'LOGS_END' in text:
            import base64
            encoded=text.split('LOGS_BEGIN',1)[1].split('LOGS_END',1)[0]
            (out/'guest-logs.tar.gz').write_bytes(base64.b64decode(encoded))
        summary='\n'.join(line for line in text.splitlines() if 'PX3_' in line)+'\n'
        (out/'linux-summary.txt').write_text(summary);print(summary,end='')
        if 'PX3_EXIT=0' not in text: raise RuntimeError('guest failed; see linux-console.log.gz')
        return text

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    p.add_argument('--image',type=Path,default=ROOT/'.build/p-rdmsr-admission-20261009/arch/x86/boot/bzImage')
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    commands=[]
    with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
        work=Path(tmp)
        def run(argv):
            commands.append(list(map(str,argv)))
            r=subprocess.run(commands[-1],capture_output=True)
            with gzip.open(out/'build.log.gz','ab') as f:f.write(r.stdout+r.stderr)
            (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode()
            return r.stdout
        run(['clang++-18','-O2','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fno-pic','-no-pie','-mno-red-zone','-mno-sse','-mno-mmx','-nostdlib','-Wl,-T,'+str(HERE / 'guest.ld'),'-Wl,--build-id=none',HERE / 'guest.cpp','-o',work/'guest.elf'])
        run(['llvm-objcopy-18','-O','binary',work/'guest.elf',work/'guest.bin'])
        run(['clang++-18','-O2','-Wall','-Wextra','-Werror',HERE / 'kvm.cpp','-o',work/'kvm'])
        run(['llvm-objdump-18','-d',work/'guest.elf'])
        # Explicit compiler identities and disassembly are raw diagnostics.
        raw=run([work/'kvm',work/'guest.bin']);(out/'instruction.log.gz').write_bytes(gzip.compress(raw))
        text=raw.decode();print('\n'.join(line for line in text.splitlines() if line.startswith(('PX3_IRQ','PX3_VALUE'))))
        if 'PX3_DONE' not in text or 'before=1 saved=1 during=0 after=1' not in text:raise RuntimeError('instruction run incomplete')
        samples={}
        for op,mode,count,ticks in re.findall(r'PX3_CYCLES op=(\S+) round=\d+ mode=(\d) calls=(\d+) ticks=(\d+)',text):samples.setdefault((op,mode),[]).append(int(ticks)/int(count))
        result={}
        for (op,mode),values in samples.items():result.setdefault(op,{})[mode]={'minimum_tsc_ticks':min(values),'median_tsc_ticks':statistics.median(values),'maximum_tsc_ticks':max(values),'samples':len(values)}
        (out/'cycles.json').write_text(json.dumps(result,indent=2)+'\n')
        run(['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE / 'typing.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'typing'])
        run(['clang++-18','--version']);run(['qemu-system-x86_64','--version'])
        linux_guest(out,a.image.resolve(),{'typing':work/'typing'},'/typing')
        print(json.dumps(result))
if __name__=='__main__':main()
