#!/usr/bin/env python3
"""XSAVE64 versus XSAVEOPT64 restore history in a four-vCPU KVM guest; existing image in place."""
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


def recover_archive(out, error=''):
    """Remove the observed shutdown notice, retaining original bytes and CRC."""
    text = gzip.decompress((out / 'linux-console.log.gz').read_bytes()).decode()
    chunk = text.split('LOGS_BEGIN', 1)[1].split('LOGS_END', 1)[0]
    clean, notices = re.subn(r'\[\s*\d+\.\d+\] reboot: Power down\r?\n', '', chunk)
    if not notices:
        raise ValueError('No observed shutdown notice to remove')
    decoded = base64.b64decode(re.sub(r'\s+', '', clean), validate=True)
    gzip.decompress(decoded)  # Base64 decoding alone accepted the inserted notice.
    (out / 'guest-logs-recovered.tar.gz').write_bytes(decoded)
    (out / 'archive-recovery.json.gz').write_bytes(gzip.compress(
        (json.dumps({'removed_notices': notices, 'gzip_crc': 'passed',
                     'original_error': error}) + '\n').encode()))


def extract(out, error):
    rows = []
    build = out / 'build.log.gz'
    if build.exists():
        for line in gzip.decompress(build.read_bytes()).decode(errors='replace').splitlines():
            if 'warning:' in line or 'error:' in line:
                rows.append(dict(run=out.name, record='build_notice', notice=line))
    archive = out / 'guest-logs.tar.gz'
    if archive.exists():
        try:
            gzip.decompress(archive.read_bytes())
        except (gzip.BadGzipFile, EOFError) as exception:
            recover_archive(out, str(exception))
            archive = out / 'guest-logs-recovered.tar.gz'
        with tarfile.open(archive) as logs:
            text = logs.extractfile('kernel.log').read().decode(errors='replace')
            cpu = logs.extractfile('cpu.log').read().decode().split('\n\n')[0]
        invocation = 0
        cases = {}
        seen = set()
        for line in text.splitlines():
            match = re.search(r'PX3_SAVE_HISTORY_(SETUP|CASE|WORD|REG|IMAGE|BITS|BYTES|RESULT) (.*)', line)
            if not match:
                if 'clocksource: Watchdog remote CPU' in line:
                    rows.append(dict(run=out.name, record='notice', notice=line))
                continue
            kind = match[1]
            fields = dict(re.findall(r'(\w+)=([\w.-]+)', match[2]))
            if kind == 'SETUP': invocation += 1
            if kind in ('SETUP', 'CASE', 'RESULT'):
                row = dict(run=out.name, record=kind.lower(), invocation=str(invocation), **fields)
                rows.append(row)
                if kind == 'CASE':
                    key = (invocation,) + tuple(fields[k] for k in ('mode', 'filler', 'slot', 'trial'))
                    if key in cases: raise ValueError('duplicate case')
                    cases[key] = row
            else:
                key = (invocation,) + tuple(fields.pop(k) for k in ('mode', 'filler', 'slot', 'trial'))
                row = cases[key]
                if kind == 'WORD':
                    prefix = 'word' + fields.pop('word') + '_'
                elif kind == 'REG': prefix = ''
                else:
                    prefix = {'0':'ref_', '1':'opt_', '2':'baseline_'}[fields.pop('opcode')]
                    if kind in ('BITS', 'BYTES'):
                        prefix += kind.lower() + fields.pop('chunk') + '_'
                part = (key, kind, prefix)
                if part in seen: raise ValueError('duplicate case part')
                seen.add(part)
                # Full 832-byte images remain compressed raw; CSV retains
                # observed byte-change bitmaps and small component words.
                if kind != 'BYTES': row.update({prefix + k:v for k,v in fields.items()})
        facts = dict(re.findall(r'^(vendor_id|model name)\s*:\s*(.+)$', cpu, re.M))
        rows.append(dict(run=out.name, record='cpu', vendor=facts['vendor_id'], model=facts['model name']))
    console = out / 'linux-console.log.gz'
    if console.exists():
        text = gzip.decompress(console.read_bytes()).decode(errors='replace')
        for status in re.findall(r'^PX3_EXIT=(\d+)', text, re.M):
            rows.append(dict(run=out.name, record='exit', status=status))
    if error: rows.append(dict(run=out.name, record='error', error=error))
    audit_log = out / 'audit-first.log.gz'
    if audit_log.exists():
        text = gzip.decompress(audit_log.read_bytes()).decode(errors='replace')
        for notice in re.findall(r"^KeyError: .+$", text, re.M):
            rows.append(dict(run=out.name, record='audit_notice', notice=notice))
    target = HERE / 'measurements.csv'
    prior = list(csv.DictReader(target.open())) if target.exists() else []
    retained = [row for row in prior if row['run'] != out.name] + rows
    fields = ['run', 'record', 'invocation'] + sorted(set().union(*(r.keys() for r in retained)) - {'run', 'record', 'invocation'})
    with target.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
        writer.writeheader(); writer.writerows(retained)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cpu-model', default='host', help='QEMU CPU model; both profiles still use KVM')
    parser.add_argument('--extract-only', action='store_true', help='Recover/extract an existing run without another guest')
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out, kernel = args.out.resolve(), args.kernel.resolve()
    if args.extract_only:
        target = HERE / 'measurements.csv'
        prior = list(csv.DictReader(target.open())) if target.exists() else []
        errors = [r['error'] for r in prior if r['run'] == out.name and r['record'] == 'error']
        rows = extract(out, errors[0] if errors else '')
        print(json.dumps({'run': out.name, 'rows': len(rows), 'extract_only': True}))
        return
    out.mkdir(parents=True, exist_ok=False)
    # Preserve the executed small prototype even if its build or hypothesis fails.
    sources=io.BytesIO()
    with tarfile.open(fileobj=sources,mode='w') as archive:
        for name in ('Makefile','probe.c','run.py','analyze.py'):archive.add(HERE/name,arcname=name)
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
            for name in ('probe.c', 'Makefile'):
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
            linux_guest(out, kernel / 'arch/x86/boot/bzImage',
                              {'probe.ko': module / 'probe.ko'},
                              '/bin/busybox dmesg -n 1\n'
                              '/bin/busybox cat /proc/cpuinfo > /cpu.log\n'
                              '/bin/busybox insmod /probe.ko\n'
                              'run_status=$?\n/bin/busybox dmesg > /kernel.log\n'
                              '/bin/busybox test "$run_status" -eq 0 && /bin/busybox rmmod probe',
                              append='log_buf_len=4M', cpu_model=args.cpu_model)  # The preceding alignment control overflowed the default printk buffer.
    except Exception as exception:
        error = type(exception).__name__ + ':' + str(exception)
        if isinstance(exception, binascii.Error):
            recover_archive(out, error)
        else:
            raise
    finally:
        rows = extract(out, error)
        console = out / 'linux-console.log.gz'
        if console.exists():
            text = gzip.decompress(console.read_bytes()).decode(errors='replace')
            summary = '\n'.join(line for line in text.splitlines() if 'PX3_' in line) + '\n'
            (out / 'linux-summary.txt.gz').write_bytes(gzip.compress(summary.encode()))
        command = out / 'linux-command.json'
        if command.exists():
            (out / 'linux-command.json.gz').write_bytes(gzip.compress(command.read_bytes()))
        print(json.dumps({'run': out.name, 'rows': len(rows), 'error':
                          next((r['error'] for r in rows if r['record'] == 'error'), '')}))


if __name__ == '__main__':
    main()
