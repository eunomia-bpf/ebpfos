#!/usr/bin/env python3
"""Bounded compiled work at real NMI entry; stock non-sleepable controls."""
import argparse
import base64
import binascii
import csv
import gzip
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import time

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file()) / "tools"))
from kvm_guest import GuestProcess

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
HEADER_REVISION = 'b809cfaaf37b'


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
            if line.startswith('PX3_NMICTX_'):
                rows.append(dict(run=out.name,record=line.split()[0][len('PX3_NMICTX_'):].lower(),**dict(re.findall(r'(\w+)=([\w.-]+)',line))))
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
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cpu-model', default='host', help='QEMU CPU model; both profiles still use KVM')
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out, kernel = args.out.resolve(), args.kernel.resolve()
    out.mkdir(parents=True, exist_ok=False)
    # Preserve the executed small prototype even if its build or hypothesis fails.
    sources=io.BytesIO()
    with tarfile.open(fileobj=sources,mode='w') as archive:
        for name in ('Makefile','probe.c','abi.h','px3_trace.h','component.c','control.cpp','run.py','analyze.py'):archive.add(HERE/name,arcname=name)
    (out/'executed-sources.tar.gz').write_bytes(gzip.compress(sources.getvalue()))
    commands, error = [], ''
    try:
        with tempfile.TemporaryDirectory(prefix='build-', dir=out) as temporary:
            work = Path(temporary)

            def run(argv, log_stdout=True):
                commands.append(list(map(str, argv)))
                (out / 'commands.json.gz').write_bytes(gzip.compress((json.dumps(commands, indent=2) + '\n').encode()))
                result = subprocess.run(commands[-1], capture_output=True, timeout=180)
                with gzip.open(out / 'build.log.gz', 'ab') as log:
                    if log_stdout:
                        log.write(result.stdout)
                    log.write(result.stderr)
                result.check_returncode()
                return result.stdout

            # Use the image revision's headers, avoiding the previously observed
            # live-header layout/race failures. Prepared binaries are read in place.
            source = work / 'source'
            source.mkdir()
            raw = run(['git', '-C', ROOT / 'kernel', 'archive', HEADER_REVISION,
                       'Makefile', 'Kbuild', 'include', 'arch/x86', 'scripts', 'mm/vmalloc.c'],
                      log_stdout=False)
            (out / 'headers-and-build-source.tar.gz').write_bytes(gzip.compress(raw))
            with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
                archive.extractall(source, filter='data')
            prepared = work / 'prepared'
            prepared.mkdir()
            for entry in kernel.iterdir():
                if entry.name in ('Makefile', 'source', 'include', '.config'):
                    continue
                (prepared / entry.name).symlink_to(entry)
            shutil.copytree(kernel / 'include', prepared / 'include', symlinks=True)
            shutil.copy2(kernel / '.config', prepared / '.config')
            (prepared / 'source').symlink_to(source)
            module = work / 'module'
            module.mkdir()
            for name in ('probe.c','Makefile','abi.h','px3_trace.h'):
                shutil.copy2(HERE / name, module / name)
            run(['make', '-s', '-C', source, 'O=' + str(prepared),
                 'M=' + str(module), '-j2', 'modules'])
            (out / 'probe.ko.gz').write_bytes(gzip.compress((module / 'probe.ko').read_bytes()))
            (out / 'probe-disassembly.log.gz').write_bytes(gzip.compress(
                run(['objdump', '-dr', module / 'probe.o'])))
            for name, path in [('config.gz', kernel / '.config'),
                               ('image-compiler.h.gz', kernel / 'include/generated/compile.h')]:
                (out / name).write_bytes(gzip.compress(path.read_bytes()))
            run(['gcc', '--version'])
            (out / 'host-kernel.log.gz').write_bytes(gzip.compress(run(['uname', '-a'])))
            run(['qemu-system-x86_64', '--version'])
            common=['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-I/usr/include/x86_64-linux-gnu']
            run(common+['-c',HERE / 'component.c','-o',work/'component.o'])
            (out/'component.ll.gz').write_bytes(gzip.compress(run(common+['-S','-emit-llvm',HERE / 'component.c','-o','-'])))
            (out/'component-disassembly.log.gz').write_bytes(gzip.compress(run(['llvm-objdump-18','-dr',work/'component.o'])))
            run(['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE / 'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'control'])
            for name in ('component.o','control'):(out/(name+'.gz')).write_bytes(gzip.compress((work/name).read_bytes()))
            run(['clang-18','--version'])
            linux_guest(out,kernel/'arch/x86/boot/bzImage',{'probe.ko':module/'probe.ko','component.o':work/'component.o','control':work/'control'},
              '/bin/busybox dmesg -n 1\n/bin/busybox cat /proc/cpuinfo > /cpu.log\n/bin/busybox insmod /probe.ko && /control > /control-summary.log 2>&1\nrun_status=$?\n/bin/busybox cat /control-summary.log\n/bin/busybox dmesg > /kernel.log\n/bin/busybox test "$run_status" -eq 0 && /bin/busybox rmmod probe',append='log_buf_len=8M')
    except Exception as exception:
        error=type(exception).__name__+':'+str(exception);raise
    finally:
        extract(out,error)
        print(json.dumps(dict(run=out.name,error=error)))

if __name__=='__main__':main()
