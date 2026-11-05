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
    p.add_argument('--field-tool', type=Path, help='product source-write tool; emits the combined loading table')
    p.add_argument('--build', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--prepare-only', action='store_true')
    p.add_argument('--prepared', action='store_true')
    p.add_argument('--nullability-only', action='store_true')
    a = p.parse_args(guest_arguments)
    for key in ('canonical','image','btf','types_plugin','build','out'):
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

    if not a.prepared:
      command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'libbpf', '--output', a.build / 'libbpf/libbpf.a'], a.out / ('libbpf-build' + '.log'), record=a.out / 'commands.json', label='libbpf-build', env=None, cwd=ROOT)
      command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'typed-memory-prepare', '--output', a.build / 'prepare'], a.out / ('prepare-build' + '.log'), record=a.out / 'commands.json', label='prepare-build', env=None, cwd=ROOT)
      command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'field-authority.o', '--output', a.build / 'field-authority.o'], a.out / ('field-authority-build' + '.log'), record=a.out / 'commands.json', label='field-authority-build', env=None, cwd=ROOT)
      command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'field-authority-load.o', '--output', a.build / 'field-authority-load.o'], a.out / ('field-authority-load-build' + '.log'), record=a.out / 'commands.json', label='field-authority-load-build', env=None, cwd=ROOT)
      command([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'typed-pointer-control', '--output', a.build / 'control'], a.out / ('control-build' + '.log'), record=a.out / 'commands.json', label='control-build', env=None, cwd=ROOT)
    cases = [
        ('chain-trusted', 'device_is_bound', 'trusted'),
        ('chain-untrusted', 'device_is_bound', 'untrusted'),
        ('current-task', 'task_prio', 'current'),
        ('global-trusted', 'task_prio', 'walk-global'),
        ('global-untrusted', 'task_prio', 'walk-untrusted'),
        ('invalid-global-typed-arg', 'task_prio', 'invalid-global'),
        ('list-write', '__bpf_lru_node_move_to_free', 'trusted'),
        ('list-untrusted', '__bpf_lru_node_move_to_free', 'untrusted'),
        ('core-hlist-add', '__add_hash_entry', 'core-load'),
        ('core-hlist-del', 'free_hash_entry', 'core-load'),
        ('core-rbtree-insert', 'rb_insert_color', 'core-load'),
        ('core-rbtree-erase', 'rb_erase', 'core-load'),
    ]
    import os
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(a.btf))
    source = a.build / 'selected.source.bc'
    if not source.exists():
        command(['llvm-extract-18', *['--func=' + n for n in sorted({n for _, n, _ in cases})], a.canonical / 'linked-ir.bc', '-o', source], a.out / ('source-extract' + '.log'), record=a.out / 'commands.json', label='source-extract', env=None, cwd=ROOT)
    typed = a.build / 'selected.described.bc'
    command(['opt-18', '-load-pass-plugin', a.types_plugin, '-passes=ebpfos-btf-types', source, '-o', typed], a.out / ('source-describe' + '.log'), record=a.out / 'commands.json', label='source-describe', env=env, cwd=ROOT)
    compilation_failures = []
    compiled_cases = []
    for label, name, mode in cases:
        field_source = typed
        if label == 'list-write' and not a.field_tool:
            # Authority describes all source elements of the same fixed array,
            # including stores reached through a dynamic source array index.
            # This analysis does not insert a destination NULL check.
            array_source = a.build / 'field-source-array.bc'
            field_source = a.build / 'field-source-described.bc'
            command([a.build / 'prepare', typed, name, 'array-fields', array_source], a.out / ('field-array-describe' + '.log'), record=a.out / 'commands.json', label='field-array-describe', env=None, cwd=ROOT)
            command(['opt-18', '-load-pass-plugin', a.types_plugin, '-passes=ebpfos-btf-types', array_source, '-o', field_source], a.out / ('field-array-types' + '.log'), record=a.out / 'commands.json', label='field-array-types', env=env, cwd=ROOT)
        if a.field_tool:
            command([a.field_tool.resolve(), '--input', source, '--btf', a.btf, '--table', a.out / (label + '.scalars.tsv'), '--report', a.out / (label + '.sites.tsv'), '--load-table', a.build / (label + '.fields')], a.out / (label + '-fields' + '.log'), record=a.out / 'commands.json', label=label + '-fields', env=env, cwd=ROOT)
            shutil.copy2(a.build / (label + '.fields'), a.out / (label + '.fields'))
        else:
            command([a.build / 'prepare', field_source, name, 'fields-named', a.build / (label + '.fields')], a.out / (label + '-fields' + '.log'), record=a.out / 'commands.json', label=label + '-fields', env=env, cwd=ROOT)
        if a.prepared:
            compiled_cases.append((label,name,mode))
            continue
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
    if not a.prepared:
      command([a.build / 'prepare', source, 'device_is_bound', 'native', a.build / 'native.bc'], a.out / ('native-prepare' + '.log'), record=a.out / 'commands.json', label='native-prepare', env=None, cwd=ROOT)
      command(['clang-18', '-O2', '-static', a.build / 'native.bc', '-o', a.build / 'native'], a.out / ('native-build' + '.log'), record=a.out / 'commands.json', label='native-build', env=None, cwd=ROOT)
      command([a.build / 'prepare', source, '__bpf_lru_node_move_to_free', 'native-export', a.build / 'native-lru.bc'], a.out / ('native-lru-prepare' + '.log'), record=a.out / 'commands.json', label='native-lru-prepare', env=None, cwd=ROOT)
      command(['clang-18', '-O2', '-static', a.build / 'native-lru.bc', ROOT / 'tests/typed-pointer-stores/native_lists.c', '-o', a.build / 'native-lists'], a.out / ('native-lru-build' + '.log'), record=a.out / 'commands.json', label='native-lru-build', env=None, cwd=ROOT)

    # Rebuild the native driver on a prepared retry: the source initializer
    # may have changed even though the selected canonical IR has not.
    if a.prepared:
      command(['clang-18', '-O2', '-static', a.build / 'native-lru.bc', ROOT / 'tests/typed-pointer-stores/native_lists.c', '-o', a.build / 'native-lists'], a.out / ('native-lru-build' + '.log'), record=a.out / 'commands.json', label='native-lru-build', env=None, cwd=ROOT)

    if a.prepare_only:
        print('Prepared selected functions; no KVM guest started.')
        return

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
            shutil.copy2(a.build / 'native-lists', fs / 'native-lists')
            lines += ['/native', 'echo NATIVE_RC=$?', '/native-lists', 'echo NATIVE_LISTS_RC=$?']
        else:
            (fs / 'empty.fields').write_text('')
            for name, _, _ in ([] if a.nullability_only else compiled_cases):
                for suffix in ('.o', '.fields'):
                    shutil.copy2(a.build / (name + suffix), fs / (name + suffix))
                lines += [f'/control {name}.o {name}.fields ' + ('run' if name == 'chain-untrusted' else 'load')]
            if not a.nullability_only:
                shutil.copy2(a.build / 'list-write.o', fs / 'list-write-missing.o')
            lines += (['/control nullability'] if a.nullability_only else ['/control list-write-missing.o empty.fields load', 'if /control matrix; then /control calibrate; /control list-write.o list-write.fields effects; /control insertion; /control insertion-checked; else echo UNSAFE_ADMISSION_STOP; fi']) + [
                      'echo VERIFIER_LOGS_BEGIN',
                      '/bin/busybox tar -cf - *.verifier | /bin/busybox gzip -c | /bin/busybox base64',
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

    native = '' if a.nullability_only else guest('native', a.canonical / 'image.bzImage', True)
    bpf = guest('candidate', a.image)
    nrows = [s.replace('NATIVE ', '') for s in native.splitlines() if s.startswith('NATIVE input=')]
    brows = [s.replace('BPF ', '').replace(' rc=0', '') for s in bpf.splitlines() if s.startswith('BPF input=')]
    summary = {'cases': [s for s in bpf.splitlines() if s.startswith(('CASE ', 'CALIBRATION ', 'MATRIX '))],
               'function_btf': [s for s in bpf.splitlines() if s.startswith('FUNCTION ')],
               'native_cases': len(nrows), 'bpf_cases': len(brows),
               'differential_match': len(nrows) == 64 and nrows == brows,
               'compilation_failures': compilation_failures,
               'canonical': str(a.canonical), 'candidate_image': str(a.image),
               'candidate_sha256': hashlib.sha256(a.image.read_bytes()).hexdigest(),
               'native_image_sha256': hashlib.sha256((a.canonical / 'image.bzImage').read_bytes()).hexdigest(),
               'vcpus': 4, 'verifier_rules_changed': True, 'limits_changed': False,
               'scope': 'generic typed-store diagnostic; independent source globals; execution only for admitted valid controls; individual verdicts determine writer coverage'}
    (a.out / 'commands.json').write_text(json.dumps(commands, indent=2))
    summary['writer_native'] = [s for s in native.splitlines() if s.startswith('NATIVE_EFFECT ')]
    summary['writer_bpf'] = [s for s in bpf.splitlines() if s.startswith('BPF_EFFECT ')]
    summary['writer_cases'] = {}
    for name in ('lru','insertion'):
      n = [s.replace('NATIVE_EFFECT ', '') for s in summary['writer_native'] if 'case='+name+' ' in s]
      b = [s.replace('BPF_EFFECT ', '').replace(' rc=0', '') for s in summary['writer_bpf'] if 'case='+name+' ' in s]
      summary['writer_cases'][name] = {'native':len(n), 'bpf':len(b), 'match':len(b)==64 and n==b}
    summary['writer_match'] = all(x['match'] for x in summary['writer_cases'].values())
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))
