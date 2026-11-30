#!/usr/bin/env python3
"""Native leaf-PTE changes plus load-only controls under U's landed typed-store rule."""
import argparse, base64, csv, gzip, io, json, re, shutil, subprocess, tarfile, tempfile, time
from pathlib import Path

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file()) / "tools"))
from kvm_guest import GuestProcess
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
def linux_guest(out, image, files, launch, append='', cpus=4, cpu_model='host'):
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
/bin/busybox sleep 1
/bin/busybox poweroff -f
''')
        (fs/'init').chmod(0o755)
        listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
        archive=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],input=listing,cwd=fs,capture_output=True,check=True).stdout
        initrd=work/'initrd.gz';initrd.write_bytes(gzip.compress(archive,compresslevel=1))
        argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu',cpu_model,'-smp',cpus,'-m','512','-kernel',image,'-initrd',initrd,'-append','console=ttyS0 loglevel=6 panic=-1 kunit.enable=0 init=/init '+append,'-nographic','-no-reboot']))
        (out/'linux-command.json.gz').write_bytes(gzip.compress((json.dumps(argv,indent=2)+'\n').encode()))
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
        if 'LOGS_END' not in text:
            raise RuntimeError('guest serial archive truncated before LOGS_END')
        if 'LOGS_END' in text:
            import base64
            encoded=text.split('LOGS_BEGIN',1)[1].split('LOGS_END',1)[0]
            (out/'guest-logs.tar.gz').write_bytes(base64.b64decode(encoded))
        summary='\n'.join(line for line in text.splitlines() if 'PX3_' in line)+'\n'
        (out/'linux-summary.txt.gz').write_bytes(gzip.compress(summary.encode()));print(summary,end='')
        if 'PX3_EXIT=0' not in text: raise RuntimeError('guest failed; see linux-console.log.gz')
        return text


def extract(out,error=''):
    rows=[]
    for name in ('instruction.log.gz','linux-console.log.gz'):
        f=out/name
        if not f.exists():continue
        raw=gzip.decompress(f.read_bytes()).decode(errors='replace')
        for line in raw.splitlines():
            if line.startswith('PX3_PTE_'):
                rows.append(dict(run=out.name,record=line.split()[0][len('PX3_PTE_'):].lower(),**dict(re.findall(r'(\w+)=([\w.-]+)',line))))
            if 'clocksource: Watchdog remote CPU' in line:rows.append(dict(run=out.name,record='notice',notice=line))
        if name=='linux-console.log.gz':
            for status in re.findall(r'^PX3_EXIT=(\d+)',raw,re.M):rows.append(dict(run=out.name,record='exit',status=status))
    if error:rows.append(dict(run=out.name,record='error',error=error))
    target=HERE / 'measurements.csv'
    prior=list(csv.DictReader(target.open())) if target.exists() else []
    rows=[r for r in prior if r['run']!=out.name]+rows
    fields=['run','record']+sorted(set().union(*(r.keys() for r in rows))-{'run','record'})
    with target.open('w',newline='') as f:
        w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)

def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);args=a.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    commands=[];error=''
    source=io.BytesIO()
    with tarfile.open(fileobj=source,mode='w') as t:
        for n in ('guest.cpp','guest.ld','kvm.cpp','typing.cpp','run.py','analyze.py'):t.add(HERE/n,arcname=n)
    (out/'executed-sources.tar.gz').write_bytes(gzip.compress(source.getvalue()))
    try:
        with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
            work=Path(tmp)
            def run(argv,name=None):
                commands.append(list(map(str,argv)))
                (out/'commands.json.gz').write_bytes(gzip.compress((json.dumps(commands,indent=2)+'\n').encode()))
                r=subprocess.run(commands[-1],capture_output=True,timeout=120)
                if name:(out/name).write_bytes(gzip.compress(r.stdout+r.stderr))
                else:
                    with gzip.open(out/'build.log.gz','ab') as f:f.write(r.stdout+r.stderr)
                r.check_returncode();return r.stdout
            run(['clang++-18','--version']);run(['uname','-a']);run(['qemu-system-x86_64','--version'])
            flags=['-O2','-Wall','-Wextra','-Werror','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fno-pic','-no-pie','-mno-red-zone','-mno-sse','-mno-mmx','-nostdlib']
            run(['clang++-18',*flags,'-Wl,-T,'+str(HERE / 'guest.ld'),'-Wl,--build-id=none',HERE / 'guest.cpp','-o',work/'guest.elf'])
            run(['clang++-18',*[f for f in flags if f not in ('-no-pie','-nostdlib')],'-S','-emit-llvm',HERE / 'guest.cpp','-o',work/'guest.ll'])
            run(['llvm-objcopy-18','-O','binary',work/'guest.elf',work/'guest.bin'])
            run(['llvm-objdump-18','-d',work/'guest.elf'],name='guest-disassembly.log.gz')
            run(['clang++-18','-O2','-Wall','-Wextra','-Werror',HERE / 'kvm.cpp','-o',work/'kvm'])
            for n in ('guest.elf','guest.bin','guest.ll','kvm'):(out/(n+'.gz')).write_bytes(gzip.compress((work/n).read_bytes()))
            native=run([work/'kvm',work/'guest.bin'],name='instruction.log.gz').decode()
            if 'PX3_PTE_DONE calls=1024 failures=0' not in native:raise RuntimeError('native PTE update did not complete')
            run(['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/include/uapi'),HERE / 'typing.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'typing'])
            (out/'typing.gz').write_bytes(gzip.compress((work/'typing').read_bytes()))
            (out/'image-compiler.h.gz').write_bytes(gzip.compress((ROOT/'.build/u-nullable-store-kernel/include/generated/compile.h').read_bytes()))
            linux_guest(out,ROOT/'.build/u-nullable-store-kernel/arch/x86/boot/bzImage',{'typing':work/'typing'},'/typing > /typing-summary.log 2>&1\nstatus=$?\n/bin/busybox dmesg > /kernel.log\n/bin/busybox cat /proc/cpuinfo > /cpu.log\n/bin/busybox cat /typing-summary.log\n(exit $status)')
    except Exception as e:
        error=type(e).__name__+':'+str(e);raise
    finally:
        extract(out,error)
        print(json.dumps(dict(run=out.name,error=error)))
if __name__=='__main__':main()
