#!/usr/bin/env python3
"""Compile two binding selections and run separate native/eBPF KVM guests."""
import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f'))
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run = args.out.resolve()
    run.mkdir(parents=True, exist_ok=True)
    build = run/'build'
    build.mkdir(exist_ok=True)
    commands = []
    def command(label, argv, **kwargs):
        argv = list(map(str, argv))
        commands.append({'label': label, 'argv': argv})
        (run/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        with (run/(label+'.log')).open('w') as log:
            subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True, **kwargs)
    command('clang-version', ['clang', '--version'])
    command('clangxx-version', ['clang++', '--version'])
    command('opt-version', ['opt', '--version'])
    command('llc-version', ['llc', '--version'])
    source = ROOT/'tools/componentizer/static_calls/fixture.c'
    plugin = build/'static_calls.so'
    command('plugin', ['sh', ROOT/'tools/componentizer/static_calls/build.sh', plugin])
    command('source-ir', ['clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', build/'source.bc'])
    command('source-btf', ['clang', '-target', 'bpf', '-O1', '-g', '-c', source, '-o', build/'types.o'])
    env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(build/'types.o')}
    command('lower', ['opt', '-load-pass-plugin='+str(plugin), '-passes=ebpfos-static-call-lower,verify',
                      build/'source.bc', '-o', build/'lowered.bc'], env=env)
    command('driver', ['clang', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-emit-llvm', '-c',
                       HERE/'closure_driver.c', '-o', build/'driver.bc'])
    command('splitter', ['sh', ROOT/'tools/componentizer/whole_kernel/build.sh', build/'split'])
    for index, target in enumerate(('target_add', 'target_xor')):
        selection = build/f'selection-{index}.json'
        selection.write_text(json.dumps({'__SCK__sample': target})+'\n')
        command(f'bind-{index}', ['opt', '-load-pass-plugin='+str(plugin),
            '-passes=ebpfos-static-call-bind,verify', build/'lowered.bc', '-o', build/f'bound-{index}.bc'],
            env={**env, 'EBPFOS_STATIC_CALL_SELECTION': str(selection)})
        command(f'split-{index}', [build/'split', '--input', build/f'bound-{index}.bc',
            '--closure', '--out', build/f'units-{index}'])
        import csv
        with (build/f'units-{index}/functions.tsv').open() as stream:
            unit = next(row['unit'] for row in csv.DictReader(stream, delimiter='\t') if row['function'] == 'caller')
        # LLVM removes unrelated data/compiler-used metadata from the product
        # closure unit. Both targets must already be retained by split's
        # binding traversal; extraction cannot invent a missing definition.
        command(f'extract-{index}', ['llvm-extract', '--recursive', '--func=caller', '--func=target_add',
            '--func=target_xor', unit, '-o', build/f'closure-{index}.bc'])
        command(f'link-{index}', ['llvm-link', build/f'closure-{index}.bc', build/'driver.bc',
            '-o', build/f'linked-{index}.bc'])
        command(f'verify-{index}', ['opt', '-passes=verify', build/f'linked-{index}.bc',
            '-o', build/f'verified-{index}.bc'])
        command(f'bpf-{index}', ['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            build/f'verified-{index}.bc', '-o', build/f'closure-{index}.o'])
    command('native', ['clang', '-O2', '-g', '-static', '-DNATIVE_ORACLE', source,
        HERE/'closure_driver.c', HERE/'native_support.c', '-o', build/'oracle'])
    command('runner', ['clang++', '-O2', '-static', '-I', ROOT/'kernel/tools/lib',
        '-I', ROOT/'kernel/tools/include', HERE/'runner.cpp', args.canonical/'libbpf-current-cc0b.a',
        '-lelf', '-lz', '-lzstd', '-o', build/'runner'])
    images = {'execution_image': {'path': str(args.image.resolve()),
              'sha256': hashlib.sha256(args.image.read_bytes()).hexdigest()},
              'canonical_admission_image': {'path': str(args.canonical/'image.bzImage'),
              'sha256': hashlib.sha256((args.canonical/'image.bzImage').read_bytes()).hexdigest()}}
    (run/'images.json').write_text(json.dumps(images, indent=2)+'\n')
    def guest(mode, image):
        fs = build/f'rootfs-{mode}'
        if fs.exists():
            shutil.rmtree(fs)
        for directory in ('bin', 'dev', 'proc', 'sys'):
            (fs/directory).mkdir(parents=True, exist_ok=True)
        shutil.copy2('/bin/busybox', fs/'bin/busybox')
        shutil.copy2(build/('oracle' if mode == 'native' else 'runner'), fs/'run')
        if mode != 'native':
            for index in range(2):
                shutil.copy2(build/f'closure-{index}.o', fs/f'closure-{index}.o')
        (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/run RUN_ARGUMENT
status=$?
for selection in 0 1; do
  if [ -f /verifier-$selection.log ]; then
    echo SC_VERIFIER_BEGIN_$selection
    /bin/busybox gzip -c /verifier-$selection.log | /bin/busybox base64
    echo SC_VERIFIER_END_$selection
  fi
done
echo SC_RC=$status
while true; do /bin/busybox sleep 60; done
'''.replace('RUN_ARGUMENT', '--load-only' if mode == 'canonical-admission' else ''))
        (fs/'init').chmod(0o755)
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'], cwd=fs,
                                 input=listing, capture_output=True, check=True).stdout
        initramfs = build/f'{mode}.cpio.gz'
        initramfs.write_bytes(gzip.compress(archive, compresslevel=1))
        argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
            '-m', '1024', '-kernel', image, '-initrd', initramfs, '-append',
            'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init', '-nographic', '-no-reboot']))
        commands.append({'label': mode+'-kvm', 'argv': argv})
        (run/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        path = run/(mode+'-kvm.log')
        with path.open('w') as log:
            process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic()+180
            try:
                while process.poll() is None and time.monotonic()<deadline:
                    if 'SC_RC=' in path.read_text():
                        break
                    time.sleep(.2)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        text = path.read_text()
        for index in range(2):
            start, end = f'SC_VERIFIER_BEGIN_{index}', f'SC_VERIFIER_END_{index}'
            if start in text:
                encoded = text.split(start, 1)[1].split(end, 1)[0]
                (run/f'{mode}-verifier-{index}.log').write_bytes(gzip.decompress(base64.b64decode(encoded)))
        if 'SC_RC=0' not in text:
            raise RuntimeError(f'{mode} failed: {path}')
        return [line.strip() for line in text.splitlines() if line.startswith('CASE ')]
    native = guest('native', args.image.resolve())
    bpf = guest('bpf', args.image.resolve())
    if len(native) != 1024 or bpf != native:
        raise RuntimeError('native/BPF cases differ or are missing')
    # Check simple arithmetic independently of the two compiler executions.
    for line in bpf:
        _, selected, seed, x, result, add, xor_value = line.split()
        selected, seed, x, result, add, xor_value = map(int, (selected, seed, x, result, add, xor_value))
        assert x == seed-256 and add == x+7 and xor_value == x^0x55
        assert result == 3*(add if selected == 0 else xor_value)
    guest('canonical-admission', args.canonical/'image.bzImage')
    summary = {'fixture': 'synthetic static-call compiler closure', 'cases': len(bpf),
               'target_selections': ['target_add', 'target_xor'], 'differences': 0,
               'source_bodies_in_each_program': ['caller', 'target_add', 'target_xor'],
               'canonical_stock_admission': True, 'live_runtime_rebinding_tested': False,
               'configured_source_credit_added': 0,
               'runtime_blocker': 'compiled drain/publication/rollback runtime is not implemented'}
    (run/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
