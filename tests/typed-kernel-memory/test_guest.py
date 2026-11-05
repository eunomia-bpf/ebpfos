#!/usr/bin/env python3
"""One typed-memory KVM control; never a whole-image batch."""
from functools import partial
from tools.common import run_logged
from tools import toolchain
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess
from kvm_guest.command import qemu_command


import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--canonical', type=Path, required=True)
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--btf', type=Path, required=True)
    p.add_argument('--types-plugin', type=Path, required=True)
    p.add_argument('--build', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(guest_arguments)
    for key in vars(a):
        setattr(a, key, getattr(a, key).resolve())
    a.build.mkdir(parents=True, exist_ok=True)
    (a.build / 'libbpf').mkdir(exist_ok=True)
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv, env=None):
        row = {'label': label, 'argv': list(map(str, argv))}
        commands.append(row)
        with (a.out / (label + '.log')).open('wb') as log:
            rc = subprocess.run(row['argv'], cwd=ROOT, env=env,
                                stdout=log, stderr=subprocess.STDOUT).returncode
        row['rc'] = rc
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2))
        if rc:
            raise RuntimeError(f'{label} failed: {rc}')
    command = partial(run_logged, stream=True, commands=commands, record_at='start', failure=lambda result, label, expected: RuntimeError(f'{label} failed: {result.returncode}'))

    command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'libbpf', '--output', a.build / 'libbpf/libbpf.a'], a.out / ('libbpf-build' + '.log'), record=a.out / 'commands.json', label='libbpf-build', env=None, cwd=ROOT)
    command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'typed-memory-prepare', '--output', a.build / 'prepare'], a.out / ('prepare-build' + '.log'), record=a.out / 'commands.json', label='prepare-build', env=None, cwd=ROOT)
    command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'typed-memory-control', '--output', a.build / 'control'], a.out / ('control-build' + '.log'), record=a.out / 'commands.json', label='control-build', env=None, cwd=ROOT)
    cases = [
        ('chain-trusted', 'device_is_bound', 'trusted'),
        ('chain-untrusted', 'device_is_bound', 'untrusted'),
        ('current-task', 'task_prio', 'current'),
        ('global-trusted', 'task_prio', 'walk-global'),
        ('global-untrusted', 'task_prio', 'walk-untrusted'),
        ('list-write', '__bpf_lru_node_move_to_free', 'inline'),
        ('percpu-write', 'sched_idle_set_state', 'percpu'),
        ('percpu-read', 'rcu_is_cpu_rrupt_from_idle', 'percpu'),
    ]
    import os
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(a.btf))
    source = a.build / 'selected.source.bc'
    command(['llvm-extract-18', *['--func=' + n for n in sorted({n for _, n, _ in cases})], a.canonical / 'linked-ir.bc', '-o', source], a.out / ('source-extract' + '.log'), record=a.out / 'commands.json', label='source-extract', env=None, cwd=ROOT)
    typed = a.build / 'selected.described.bc'
    command(['opt-18', '-load-pass-plugin', a.types_plugin, '-passes=ebpfos-btf-types', source, '-o', typed], a.out / ('source-describe' + '.log'), record=a.out / 'commands.json', label='source-describe', env=env, cwd=ROOT)
    compilation_failures = []
    compiled_cases = []
    for label, name, mode in cases:
        command([a.build / 'prepare', typed, name, 'fields', a.build / (label + '.fields')], a.out / (label + '-fields' + '.log'), record=a.out / 'commands.json', label=label + '-fields', env=env, cwd=ROOT)
        # Candidate typed-pointer model: preserve source pointer loads. The
        # normal scalar-memory read outlining is deliberately not this model.
        command([a.build / 'prepare', source, name, mode, a.build / (label + '.bc')], a.out / (label + '-prepare' + '.log'), record=a.out / 'commands.json', label=label + '-prepare', env=None, cwd=ROOT)
        command(['opt-18', '-passes=default<O2>,globaldce,verify', a.build / (label + '.bc'), '-o', a.build / (label + '.opt.bc')], a.out / (label + '-opt' + '.log'), record=a.out / 'commands.json', label=label + '-opt', env=None, cwd=ROOT)
        try:
            command(['llc-18', '-march=bpf', '-filetype=obj', a.build / (label + '.opt.bc'), '-o', a.build / (label + '.o')], a.out / (label + '-llc' + '.log'), record=a.out / 'commands.json', label=label + '-llc', env=None, cwd=ROOT)
        except RuntimeError:
            compilation_failures.append({'case': label, 'stage': 'llc',
                                         'log': label + '-llc.log'})
            continue
        compiled_cases.append((label, name, mode))
    command([a.build / 'prepare', source, 'device_is_bound', 'native', a.build / 'native.bc'], a.out / ('native-prepare' + '.log'), record=a.out / 'commands.json', label='native-prepare', env=None, cwd=ROOT)
    command(['clang-18', '-O2', '-static', a.build / 'native.bc', '-o', a.build / 'native'], a.out / ('native-build' + '.log'), record=a.out / 'commands.json', label='native-build', env=None, cwd=ROOT)

    def guest(label, image, native=False):
        fs = a.build / ('fs-' + label)
        for folder in ('bin', 'dev', 'proc', 'sys'):
            (fs / folder).mkdir(parents=True, exist_ok=True)
        shutil.copy2('/bin/busybox', fs / 'bin/busybox')
        shutil.copy2(a.build / ('native' if native else 'control'), fs / ('native' if native else 'control'))
        lines = ['#!/bin/busybox sh', '/bin/busybox mount -t devtmpfs devtmpfs /dev',
                 '/bin/busybox mount -t proc proc /proc', '/bin/busybox uname -a',
                 '/bin/busybox mount -t sysfs sysfs /sys',
                 'echo CONTROL_CPUS=$(/bin/busybox nproc)', 'cd /']
        if native:
            lines += ['/native', 'echo NATIVE_RC=$?']
        else:
            for name, _, _ in compiled_cases:
                for suffix in ('.o', '.fields'):
                    shutil.copy2(a.build / (name + suffix), fs / (name + suffix))
                lines += [f'/control {name}.o {name}.fields ' + ('run' if name == 'chain-untrusted' else 'load')]
            shutil.copy2(a.build / 'list-write.o', fs / 'list-write-missing.o')
            lines += ['/control list-write-missing.o empty.fields load', '/control calibrate',
                      'echo VERIFIER_LOGS_BEGIN',
                      '/bin/busybox tar -cf - *.verifier *.jit | /bin/busybox gzip -c | /bin/busybox base64',
                      'echo VERIFIER_LOGS_END']
        lines += ['echo CONTROL_COMPLETE', '/bin/busybox sync',
                  '/bin/busybox sleep 1', '/bin/busybox poweroff -f']
        (fs / 'init').write_text('\n'.join(lines) + '\n')
        (fs / 'init').chmod(0o755)
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                                  cwd=fs, input=listing, capture_output=True, check=True).stdout
        initrd = a.build / (label + '.initramfs.gz')
        initrd.write_bytes(gzip.compress(archive, compresslevel=1))
        argv = qemu_command(image, initrd)
        serial = a.out / (label + '.serial.log')
        with serial.open('w') as log:
            process = GuestProcess(argv, timeout=180, stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 180
                while process.poll() is None and time.monotonic() < deadline:
                    if 'CONTROL_COMPLETE' in serial.read_text():
                        break
                    time.sleep(.5)
            finally:
                process.shutdown()
        commands.append({'label': label, 'argv': argv, 'rc': process.returncode})
        text = serial.read_text()
        if 'CONTROL_COMPLETE' not in text or 'CONTROL_CPUS=4' not in text:
            raise RuntimeError(f'Incomplete {label} guest')
        if not native:
            encoded = text.split('VERIFIER_LOGS_BEGIN\n', 1)[1].split('VERIFIER_LOGS_END', 1)[0]
            (a.out / 'verifier-logs.tar.gz').write_bytes(base64.b64decode(encoded))
        return text

    native = guest('native', a.canonical / 'image.bzImage', True)
    bpf = guest('candidate', a.image)
    nrows = [s.replace('NATIVE ', '') for s in native.splitlines() if s.startswith('NATIVE input=')]
    brows = [s.replace('BPF ', '').replace(' rc=0', '') for s in bpf.splitlines() if s.startswith('BPF input=')]
    summary = {'cases': [s for s in bpf.splitlines() if s.startswith(('CASE ', 'CALIBRATION '))],
               'native_cases': len(nrows), 'bpf_cases': len(brows),
               'differential_match': len(nrows) == 64 and nrows == brows,
               'compilation_failures': compilation_failures,
               'canonical': str(a.canonical), 'candidate_image': str(a.image),
               'candidate_sha256': hashlib.sha256(a.image.read_bytes()).hexdigest(),
               'native_image_sha256': hashlib.sha256((a.canonical / 'image.bzImage').read_bytes()).hexdigest(),
               'vcpus': 4, 'verifier_rules_changed': False, 'limits_changed': False,
               'scope': 'typed-memory candidate, canonical leaf reads executed on private diagnostic kernel objects'}
    (a.out / 'commands.json').write_text(json.dumps(commands, indent=2))
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))
