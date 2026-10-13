#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Scoped original-native user-window differential; two independent KVM guests."""
import argparse
import base64
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if gzip.decompress(path.read_bytes()) == data:
            return path
        attempt = 1
        candidate = path.with_name(path.stem + f'.attempt{attempt}' + path.suffix)
        while candidate.exists():
            attempt += 1
            candidate = path.with_name(path.stem + f'.attempt{attempt}' + path.suffix)
        path = candidate
    path.write_bytes(gzip.compress(data))
    return path


def command(raw, argv, name, **kwargs):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, **kwargs)
    packed(raw / (name + '.log.gz'),
           (json.dumps(dict(argv=argv, rc=result.returncode)) + '\n').encode()
           + result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(name + ': ' + result.stderr.decode(errors='replace')[-2500:])
    return result.stdout


def guest(raw, work, image, files, launch, label, *, kernel_args=()):
    fs = work / (label + '-fs')
    for directory in ('bin', 'dev', 'proc', 'sys', 'output'):
        (fs / directory).mkdir(parents=True, exist_ok=True)
    shutil.copyfile('/bin/busybox', fs / 'bin/busybox')
    (fs / 'bin/busybox').chmod(0o755)
    for name, source in files.items():
        shutil.copyfile(source, fs / name)
        (fs / name).chmod(0o755)
    script = ['#!/bin/busybox sh',
              '/bin/busybox mount -t devtmpfs devtmpfs /dev',
              '/bin/busybox mount -t proc proc /proc',
              '/bin/busybox mount -t sysfs sysfs /sys',
              '/bin/busybox uname -a > /output/version',
              '/bin/busybox sha256sum /sys/kernel/btf/vmlinux > /output/btf.sha256',
              *launch,
              '/bin/busybox dmesg > /output/kernel.log',
              'echo USER_WINDOW_DATA_BEGIN',
              '/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64',
              'echo USER_WINDOW_DATA_END', 'echo USER_WINDOW_COMPLETE',
              '/bin/busybox sync', '/bin/busybox sleep 1', '/bin/busybox poweroff -f']
    (fs / 'init').write_text('\n'.join(script) + '\n')
    (fs / 'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                             cwd=fs, input=listing, capture_output=True, check=True)
    initrd = packed(work / (label + '.initramfs.gz'), archive.stdout)
    argv = ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
            '-m', '1024', '-kernel', str(image), '-initrd', str(initrd),
            '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
            '-nographic', '-no-reboot']
    if kernel_args:
        argv[argv.index('-append') + 1] += ' ' + ' '.join(kernel_args)
    packed(raw / (label + '.command.json.gz'), json.dumps(dict(
        argv=argv, image_sha256=sha(image), inputs={name: sha(path) for name, path in files.items()})).encode())
    serial = work / (label + '.serial.log')
    start = time.monotonic()
    with serial.open('wb') as stream:
        process = GuestProcess(argv, timeout=240, stdout=stream, stderr=subprocess.STDOUT)
        try:
            while process.poll() is None:
                with serial.open('rb') as tail:
                    tail.seek(max(0, serial.stat().st_size - 8192))
                    complete = b'USER_WINDOW_COMPLETE' in tail.read()
                if complete:
                    break
                time.sleep(.5)
        finally:
            process.shutdown()
    output = serial.read_bytes()
    packed(raw / (label + '.serial.log.gz'), output)
    serial.unlink()
    complete = b'USER_WINDOW_COMPLETE' in output
    packed(raw / (label + '.guest.json.gz'), json.dumps(dict(
        complete=complete, returncode=process.returncode,
        elapsed_seconds=time.monotonic() - start, host_reclaimed=process.host_reclaimed,
        source_admission_claim=False)).encode())
    if not complete:
        raise RuntimeError(label + ' guest incomplete; compressed serial retained')
    wire = output.split(b'USER_WINDOW_DATA_BEGIN', 1)[1].split(b'USER_WINDOW_DATA_END', 1)[0]
    payload = base64.b64decode(b''.join(wire.split()), validate=True)
    packed(raw / (label + '.output.tar.gz'), gzip.decompress(payload))
    result = {}
    with tarfile.open(fileobj=io.BytesIO(gzip.decompress(payload)), mode='r:') as archive:
        for member in archive:
            if member.isfile():
                name = member.name.removeprefix('./')
                data = archive.extractfile(member).read()
                result[name] = data
                packed(raw / label / (name + '.gz'), data)
    if result.get('execution.rc', b'').strip() != b'0':
        raise RuntimeError(label + ' execution failed: ' + result.get('execution.log', b'').decode(errors='replace')[-2000:])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=Path('/tmp/sc-native-user-window'))
    parser.add_argument('--raw', type=Path, default=ROOT / 'results/sc-native-user-window-20261012')
    parser.add_argument('--kernel-build', type=Path, default=ROOT / '.build/sc-native-set/image')
    parser.add_argument('--plugin', type=Path, default=Path('/tmp/native-set-compiler/btf-types.so'))
    parser.add_argument('--native-list', type=Path, default=ROOT / 'kernel/include/linux/ebpfos_native_set.def')
    parser.add_argument('--libbpf-build', type=Path, default=ROOT / '.build/sc-native-set/image/tools/bpf/resolve_btfids/libbpf')
    parser.add_argument('--oracle-source', type=Path, default=Path('/var/tmp/sc-native-user-window-oracle/source'))
    parser.add_argument('--oracle-build', type=Path, default=Path('/var/tmp/sc-native-user-window-oracle/image'))
    parser.add_argument('--oracle-image', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage')
    parser.add_argument('--extract', type=Path, default=ROOT / 'experiments/sc-static-calls/native-user-window-20261012-differential.csv')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--run-only', action='store_true')
    args = parser.parse_args()
    raw, work = args.raw.resolve(), args.work.resolve()
    raw.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    paths = [HERE / name for name in ('user_window_api.h', 'user_window_oracle.c',
             'user_window_caller.c', 'user_window_execute.c', 'user_window_module.mk', 'user_window_run.py')]
    for path in paths:
        packed(raw / 'source' / (path.name + '.gz'), path.read_bytes())
    identity = dict(source={str(path.relative_to(ROOT)): sha(path) for path in paths},
        compiled_image=str(args.kernel_build), image_sha256=sha(args.kernel_build / 'arch/x86/boot/bzImage'),
        btf_sha256=sha(args.kernel_build / 'vmlinux'), plugin_sha256=sha(args.plugin),
        native_list_sha256=sha(args.native_list), oracle_image_sha256=sha(args.oracle_image),
        libbpf_archive_sha256=sha(args.libbpf_build / 'libbpf.a'),
        oracle_source=str(args.oracle_source), oracle_build=str(args.oracle_build),
        compiled_config_sha256=sha(args.kernel_build / '.config'),
        oracle_config_sha256=sha(args.oracle_build / '.config'), source_admission_claim=False,
        scope='Synthetic diagnostic callers of three complete original native user-access functions; separate oracle image has MODULES=y')
    packed(raw / 'differential-inputs.json.gz', json.dumps(identity, indent=2).encode())
    for label, path in [('compiled', args.kernel_build / '.config'), ('oracle', args.oracle_build / '.config')]:
        packed(raw / (label + '.config.gz'), path.read_bytes())
    module = work / 'module'
    module.mkdir(exist_ok=True)
    if not args.run_only:
        for name in ('user_window_oracle.c', 'user_window_api.h'):
            shutil.copyfile(HERE / name, module / name)
        shutil.copyfile(HERE / 'user_window_module.mk', module / 'Makefile')
        release = (args.oracle_build / 'include/config/kernel.release').read_text().strip()
        command(raw, ['make', '-s', '-C', args.oracle_source, 'O=' + str(args.oracle_build),
                      'M=' + str(module), 'KERNELRELEASE=' + release, '-j2', 'modules'], 'oracle-module-build')
        command(raw, ['objdump', '-dr', module / 'user_window_oracle.o'], 'oracle-module-disassembly')
        library = args.libbpf_build / 'libbpf.a'
        command(raw, ['gcc', '-O2', '-Wall', '-Wextra', '-static',
                      '-I' + str(args.libbpf_build / 'include'),
                      '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                      HERE / 'user_window_execute.c', library, '-lelf', '-lz', '-lzstd',
                      '-o', work / 'execute'], 'build-executor')
        command(raw, ['clang-18', '-O2', '-g', '-target', 'bpf', '-emit-llvm', '-c',
                      HERE / 'user_window_caller.c', '-o', work / 'caller.raw.bc'], 'build-diagnostic-caller')
        env = {**os.environ, 'EBPFOS_NATIVE_SET': str(args.native_list.resolve()),
               'EBPFOS_TYPE_BTF': str((args.kernel_build / 'vmlinux').resolve())}
        command(raw, ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                      '-passes=ebpfos-native-set,verify', work / 'caller.raw.bc', '-o', work / 'caller.bc'],
                'import-native-prototypes', env=env)
        command(raw, ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'caller.bc',
                      '-o', work / 'caller.o'], 'codegen-diagnostic-caller')
        command(raw, ['llvm-readelf-18', '-r', work / 'caller.o'], 'diagnostic-relocations')
        for name, path in [('oracle.ko', module / 'user_window_oracle.ko'), ('caller.o', work / 'caller.o'),
                           ('caller.bc', work / 'caller.bc'), ('execute', work / 'execute')]:
            packed(raw / (name + '.gz'), path.read_bytes())
    if args.build_only:
        print('Built diagnostic adapters only; no guest execution or source admission claim.')
        return
    common = {'execute': work / 'execute'}
    oracle = guest(raw, work, args.oracle_image, {**common, 'oracle.ko': module / 'user_window_oracle.ko'},
        ['/bin/busybox insmod /oracle.ko > /output/module.log 2>&1',
         'echo $? > /output/module.rc',
         '/execute native unused > /output/cases.csv 2> /output/execution.log',
         'echo $? > /output/execution.rc'], 'oracle')
    compiled = guest(raw, work, args.kernel_build / 'arch/x86/boot/bzImage', {**common, 'caller.o': work / 'caller.o'},
        ['/execute compiled /caller.o > /output/cases.csv 2> /output/execution.log',
         'echo $? > /output/execution.rc'], 'compiled')
    rows = lambda result: list(csv.DictReader(io.StringIO(result['cases.csv'].decode())))
    native, actual = rows(oracle), rows(compiled)
    if len(native) != 58 or len(actual) != 58:
        raise RuntimeError('incomplete case table; raw retained')
    fields = list(native[0]) + ['match']
    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for left, right in zip(native, actual):
        writer.writerow({**left, 'match': int(left == right)})
    extract = text.getvalue().encode()
    packed(raw / 'comparison.csv.gz', extract)
    args.extract.parent.mkdir(parents=True, exist_ok=True)
    args.extract.write_bytes(extract)
    matches = sum(left == right for left, right in zip(native, actual))
    packed(raw / 'comparison.json.gz', json.dumps(dict(
        calls=58, matches=matches, diagnostic_admitted=True, source_admissions=None,
        original_native_bodies=True, separate_kvm_guests=True)).encode())
    if matches != 58:
        raise RuntimeError(f'native/compiled differential {matches}/58; raw retained')
    print('Separate KVM differential matched 58/58 calls. One synthetic caller admitted; no Linux source-admission claim.')


if __name__ == '__main__':
    main()
