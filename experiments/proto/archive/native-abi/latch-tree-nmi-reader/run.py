#!/usr/bin/env python3
"""One selected WK unit and one native, four-vCPU KVM module run."""
import argparse, base64, gzip, io, json, shutil, subprocess, tarfile, time, zipfile
from pathlib import Path

import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file()) / "tools"))
from kvm_guest import GuestProcess

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
NATIVE = ROOT / '.build/kvm-test-kernel-x86_64'
HEADERS = ROOT / 'results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz'

def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data))

def command(out, argv, name):
    argv = list(map(str, argv))
    p = subprocess.run(argv, capture_output=True)
    packed(out / (name + '.log.gz'), json.dumps({'argv': argv, 'rc': p.returncode}).encode()
           + b'\n' + p.stdout + p.stderr)
    if p.returncode:
        raise RuntimeError(name + ': ' + p.stderr.decode(errors='replace')[-3000:])
    return p.stdout

def guest(out, work, module):
    fs = work / 'guest/fs'
    fs.mkdir(parents=True)
    for name in ['bin', 'dev', 'proc', 'sys', 'output']:
        (fs / name).mkdir()
    shutil.copyfile('/bin/busybox', fs / 'bin/busybox')
    (fs / 'bin/busybox').chmod(0o755)
    shutil.copyfile(module, fs / 'probe.ko')
    (fs / 'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox dmesg -n 1
/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1
echo $? > /output/insmod.rc
/bin/busybox rmmod probe > /output/rmmod.log 2>&1
echo $? > /output/rmmod.rc
/bin/busybox dmesg > /output/kernel.log
/bin/busybox cat /proc/cpuinfo > /output/cpuinfo
/bin/busybox cat /proc/version > /output/version
/bin/busybox uname -a > /output/uname
echo PROTO_RESULTS_BEGIN
/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64
echo PROTO_RESULTS_END
echo PROTO_COMPLETE
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''')
    (fs / 'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    cpio = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'], cwd=fs,
                          input=listing, capture_output=True, check=True)
    packed(out / 'cpio.log.gz', cpio.stderr)
    initrd = fs.parent / 'initramfs.gz'
    packed(initrd, cpio.stdout)
    argv = ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4', '-m', '1024',
            '-kernel', str(NATIVE / 'arch/x86/boot/bzImage'), '-initrd', str(initrd),
            '-append', 'console=ttyS0 loglevel=3 log_buf_len=2M panic=-1 kunit.enable=0 init=/init',
            '-nographic', '-no-reboot']
    packed(out / 'qemu-command.json.gz', json.dumps({'argv': argv}).encode())
    serial = fs.parent / 'serial.log'
    with serial.open('wb') as stream:
        p = GuestProcess(argv, stdout=stream, stderr=subprocess.STDOUT, timeout=240)
        start = time.monotonic()
        try:
            while p.poll() is None and time.monotonic() - start < 240:
                with serial.open('rb') as f:
                    f.seek(max(0, serial.stat().st_size - 8192))
                    tail = f.read()
                if b'PROTO_COMPLETE' in tail:
                    break
                time.sleep(.5)
        finally:
            p.shutdown()
    raw = serial.read_bytes()
    packed(out / 'serial.log.gz', raw)
    if b'PROTO_COMPLETE' not in raw:
        raise RuntimeError('Native guest did not complete')
    encoded = raw.split(b'PROTO_RESULTS_BEGIN', 1)[1].split(b'PROTO_RESULTS_END', 1)[0]
    data = base64.b64decode(b''.join(encoded.split()), validate=True)
    (out / 'guest-output.tar.gz').write_bytes(data)
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for member in archive:
            if member.isfile():
                packed(out / 'native' / (member.name.removeprefix('./') + '.gz'),
                       archive.extractfile(member).read())
    if gzip.decompress((out / 'native/insmod.rc.gz').read_bytes()).strip() != b'0':
        raise RuntimeError('Module invocation failed')
    if gzip.decompress((out / 'native/rmmod.rc.gz').read_bytes()).strip() != b'0':
        raise RuntimeError('Module removal failed')
    log = gzip.decompress((out / 'native/kernel.log.gz').read_bytes())
    if b'PX_LATCH_COMPLETE,672,2016,24,0' not in log:
        raise RuntimeError('Missing complete result, or a positive control failed')

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    out = p.parse_args().out.resolve()
    out.mkdir(exist_ok=True)
    work = out / 'work'
    work.mkdir()
    try:
        for name in ['run.py', 'probe.c', 'Makefile']:
            packed(out / (name + '.gz'), (HERE / name).read_bytes())
        with gzip.open(ROOT / 'results/wk-20261011T002309Z/per-function.jsonl.gz', 'rt') as f:
            for line in f:
                row = json.loads(line)
                if row['function'] == 'bpf_ksym_find':
                    break
            else:
                raise RuntimeError('Selected WK row absent')
        packed(out / 'wk-row.json.gz', json.dumps(row).encode())
        key = row['compilation_cache_key']
        with zipfile.ZipFile(ROOT / 'results/wk-cache/records' / key[:2] / (key + '.zip')) as z:
            record = json.loads(z.read('record.json'))
        packed(out / 'cache-record.json.gz', json.dumps(record).encode())
        h = record['outputs']['unit']
        unit = gzip.decompress((ROOT / 'results/wk-cache/blobs' / h[:2] / (h + '.gz')).read_bytes())
        packed(out / 'unit.bc.gz', unit)
        (work / 'unit.bc').write_bytes(unit)
        command(out, ['llvm-dis-18', work / 'unit.bc', '-o', work / 'unit.ll'], 'unit-ir')
        packed(out / 'unit.ll.gz', (work / 'unit.ll').read_bytes())
        command(out, ['opt-18', '-passes=print<loops>', work / 'unit.bc', '-disable-output'], 'unit-loops')
        source = work / 'source'
        source.mkdir()
        with tarfile.open(HEADERS, 'r:gz') as archive:
            archive.extractall(source, filter='data')
        prepared = work / 'prepared'
        prepared.mkdir()
        for entry in NATIVE.iterdir():
            if entry.name not in ('Makefile', 'source', 'include', '.config'):
                (prepared / entry.name).symlink_to(entry)
        shutil.copytree(NATIVE / 'include', prepared / 'include', symlinks=True)
        shutil.copyfile(NATIVE / '.config', prepared / '.config')
        (prepared / 'source').symlink_to(source)
        module = work / 'module'
        module.mkdir()
        for name in ['probe.c', 'Makefile']:
            shutil.copyfile(HERE / name, module / name)
        command(out, ['gcc', '--version'], 'native-compiler')
        command(out, ['qemu-system-x86_64', '--version'], 'qemu-version')
        command(out, ['make', '-s', '-C', source, 'O=' + str(prepared),
                      'M=' + str(module), '-j2', 'modules'], 'module-build')
        packed(out / 'probe.ko.gz', (module / 'probe.ko').read_bytes())
        command(out, ['objdump', '-dr', module / 'probe.o'], 'module-disassembly')
        packed(out / 'native-config.gz', (NATIVE / '.config').read_bytes())
        packed(out / 'native-compile.h.gz', (NATIVE / 'include/generated/compile.h').read_bytes())
        for name in ['rbtree_latch.h', 'seqlock.h']:
            packed(out / (name + '.gz'), (source / 'include/linux' / name).read_bytes())
        guest(out, work, module / 'probe.ko')
        packed(out / 'completion.json.gz', json.dumps({'nmis': 672, 'step_comparisons': 2016,
               'validation_changes': 24, 'bpf_entry_executions': 0, 'fresh_bpf_loads': 0}).encode())
        print('Native latch-reader NMI and validation controls complete', flush=True)
    finally:
        with tarfile.open(out / 'work.tar.gz', 'w:gz', dereference=False) as archive:
            archive.add(work, arcname='work')

if __name__ == '__main__':
    main()
