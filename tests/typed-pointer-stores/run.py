#!/usr/bin/env python3
"""One typed-memory KVM control; never a whole-image batch."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]


def main():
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
    a = p.parse_args()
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

    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                     '--system-libs', '--libs', 'core', 'irreader',
                                     'bitwriter', 'transformutils'], text=True).split()
    if not a.prepared:
      command('libbpf-build', ['make', '-C', ROOT / 'kernel/tools/lib/bpf',
                            f'OUTPUT={a.build / "libbpf"}/', '-j4'])
      command('prepare-build', ['clang++-18', *flags, '-O1', '-Ikernel/tools/lib',
                             ROOT / 'tests/typed-kernel-memory/prepare.cpp',
                             a.build / 'libbpf/libbpf.a', '-lelf', '-lz', '-lzstd',
                             '-o', a.build / 'prepare'])
      command('field-authority-build', ['clang-18', '-std=c11', '-O2',
                              '-Ikernel/tools/lib', '-Ikernel/tools/include', '-Ikernel/tools/include/uapi',
                              '-c', ROOT / 'tools/componentizer/idioms/field_authority.c',
                              '-o', a.build / 'field-authority.o'])
      command('field-authority-load-build', ['clang-18', '-std=c11', '-O2',
                              '-Ikernel/tools/lib', '-Ikernel/tools/include', '-Ikernel/tools/include/uapi',
                              '-c', ROOT / 'tools/componentizer/idioms/field_authority_load.c',
                              '-o', a.build / 'field-authority-load.o'])
      command('control-build', ['clang++-18', '-std=c++17', '-O2', '-static',
                              '-Ikernel/tools/lib', '-Ikernel/tools/include', '-Ikernel/include/uapi',
                              ROOT / 'tests/typed-pointer-stores/control.cpp',
                              a.build / 'field-authority.o',
                              a.build / 'field-authority-load.o',
                              a.build / 'libbpf/libbpf.a', '-lelf', '-lz', '-lzstd',
                              '-o', a.build / 'control'])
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
        command('source-extract', ['llvm-extract-18',
                              *['--func=' + n for n in sorted({n for _, n, _ in cases})],
                              a.canonical / 'linked-ir.bc', '-o', source])
    typed = a.build / 'selected.described.bc'
    command('source-describe', ['opt-18', '-load-pass-plugin', a.types_plugin,
                               '-passes=ebpfos-btf-types', source, '-o', typed], env)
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
            command('field-array-describe', [a.build / 'prepare', typed, name,
                                           'array-fields', array_source])
            command('field-array-types', ['opt-18', '-load-pass-plugin', a.types_plugin,
                                         '-passes=ebpfos-btf-types', array_source,
                                         '-o', field_source], env)
        if a.field_tool:
            command(label + '-fields', [a.field_tool.resolve(), '--input', source, '--btf', a.btf,
                    '--table', a.out / (label + '.scalars.tsv'), '--report', a.out / (label + '.sites.tsv'),
                    '--load-table', a.build / (label + '.fields')], env)
            shutil.copy2(a.build / (label + '.fields'), a.out / (label + '.fields'))
        else:
            command(label + '-fields', [a.build / 'prepare', field_source, name, 'fields-named', a.build / (label + '.fields')], env)
        if a.prepared:
            compiled_cases.append((label,name,mode))
            continue
        # Candidate typed-pointer model: preserve source pointer loads. The
        # normal scalar-memory read outlining is deliberately not this model.
        command(label + '-prepare', [a.build / 'prepare', source, name, mode, a.build / (label + '.bc')])
        command(label + '-opt', ['opt-18', '-passes=default<O2>,globaldce,verify',
                                a.build / (label + '.bc'), '-o', a.build / (label + '.opt.bc')])
        try:
            command(label + '-llc', ['llc-18', '-march=bpf', '-filetype=obj',
                                    a.build / (label + '.opt.bc'), '-o', a.build / (label + '.o')])
        except RuntimeError:
            compilation_failures.append({'case': label, 'stage': 'llc',
                                         'log': label + '-llc.log'})
            continue
        compiled_cases.append((label, name, mode))
    if not a.prepared:
      command('native-prepare', [a.build / 'prepare', source, 'device_is_bound',
                               'native', a.build / 'native.bc'])
      command('native-build', ['clang-18', '-O2', '-static', a.build / 'native.bc', '-o', a.build / 'native'])
      command('native-lru-prepare', [a.build / 'prepare', source, '__bpf_lru_node_move_to_free',
                                   'native-export', a.build / 'native-lru.bc'])
      command('native-lru-build', ['clang-18', '-O2', '-static', a.build / 'native-lru.bc',
                                  ROOT / 'tests/typed-pointer-stores/native_lists.c', '-o', a.build / 'native-lists'])

    # Rebuild the native driver on a prepared retry: the source initializer
    # may have changed even though the selected canonical IR has not.
    if a.prepared:
      command('native-lru-build', ['clang-18', '-O2', '-static', a.build / 'native-lru.bc',
                                  ROOT / 'tests/typed-pointer-stores/native_lists.c', '-o', a.build / 'native-lists'])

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
        lines += ['echo CONTROL_COMPLETE', 'while true; do /bin/busybox sleep 60; done']
        (fs / 'init').write_text('\n'.join(lines) + '\n')
        (fs / 'init').chmod(0o755)
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                                  cwd=fs, input=listing, capture_output=True, check=True).stdout
        initrd = a.build / (label + '.initramfs.gz')
        initrd.write_bytes(gzip.compress(archive, compresslevel=1))
        argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
                             '-m', '1024', '-kernel', image, '-initrd', initrd,
                             '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
                             '-nographic', '-no-reboot']))
        serial = a.out / (label + '.serial.log')
        with serial.open('w') as log:
            process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 180
                while process.poll() is None and time.monotonic() < deadline:
                    if 'CONTROL_COMPLETE' in serial.read_text():
                        break
                    time.sleep(.5)
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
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


if __name__ == '__main__':
    main()
