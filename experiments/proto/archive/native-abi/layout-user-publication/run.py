#!/usr/bin/env python3
"""Build a layout-user publication control and execute separate native/JIT KVM boots."""
import argparse
import gzip
import importlib.util
import json
import shutil
import subprocess
import tarfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
KERNEL = ROOT / '.build/kvm-test-kernel-x86_64'
SOURCES = ('abi.h', 'layout.h', 'maps.h', 'step.h', 'migration.h', 'component.c', 'replacement.c', 'native.c', 'control.cpp', 'run.py')

def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data))

def command(out, args, name):
    args = list(map(str, args))
    result = subprocess.run(args, capture_output=True)
    packed(out / (name + '.log.gz'), json.dumps(dict(argv=args, rc=result.returncode)).encode()
           + b'\n' + result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(name + ': ' + result.stderr.decode(errors='replace')[-3000:])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir()
    work = out / 'work'
    work.mkdir()
    for name in SOURCES:
        packed(out / (name + '.gz'), (HERE / name).read_bytes())
    spec = importlib.util.spec_from_file_location('transport', ROOT / 'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py')
    packed(out / 'transport-run.py.gz', Path(spec.origin).read_bytes())
    transport = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transport)
    try:
        common = ['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3', '-I/usr/include/x86_64-linux-gnu']
        for name, fixture, defines in [('component', 'component.c', []), ('writer', 'replacement.c', ['-DREORDERED']), ('reader', 'replacement.c', ['-DREORDERED', '-DREADER'])]:
            command(out, [*common, *defines, '-c', HERE / fixture, '-o', work / (name + '.o')], name + '-build')
            command(out, [*common, *defines, '-S', '-emit-llvm', HERE / fixture, '-o', work / (name + '.ll')], name + '-ir')
            command(out, ['llvm-objdump-18', '-dr', work / (name + '.o')], name + '-disassembly')
            command(out, [ROOT / 'kernel/tools/bpf/bpftool/bpftool', 'btf', 'dump', 'file', work / (name + '.o'), 'format', 'raw'], name + '-btf')
            for suffix in ('.o', '.ll'):
                packed(out / (name + suffix + '.gz'), (work / (name + suffix)).read_bytes())
        native_objects = []
        for name, generation, defines in [('original', 0, []), ('new', 1, ['-DREORDERED'])]:
            obj = work / ('native-' + name + '.o')
            command(out, ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-DGENERATION=' + str(generation), '-DNATIVE_WRITE=native_' + name + '_write', '-DNATIVE_READ=native_' + name + '_read', *defines, '-c', HERE / 'native.c', '-o', obj], 'native-' + name + '-build')
            command(out, ['objdump', '-dr', obj], 'native-' + name + '-disassembly')
            packed(out / (obj.name + '.gz'), obj.read_bytes())
            native_objects.append(obj)
        command(out, ['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include', HERE / 'control.cpp', *native_objects, '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-pthread', '-o', work / 'control'], 'control-build')
        command(out, ['clang-18', '--version'], 'compiler')
        command(out, ['qemu-system-x86_64', '--version'], 'qemu')
        for name, path in [('control', work / 'control'), ('image-config', KERNEL / '.config'), ('image-compile.h', KERNEL / 'include/generated/compile.h')]:
            packed(out / (name + '.gz'), path.read_bytes())
        for mode in ('native', 'compiled'):
            files = {'control': work / 'control'}
            if mode == 'compiled':
                files.update({name + '.o': work / (name + '.o') for name in ('component', 'writer', 'reader')})
            launch = '/control ' + mode + ' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out, work, KERNEL / 'arch/x86/boot/bzImage', files, launch, mode)
            if gzip.decompress((out / mode / 'control.rc.gz').read_bytes()).strip() != b'0':
                raise RuntimeError(mode + ' controller failed')
            if mode == 'compiled':
                jit = work / 'base-jit.bin'
                jit.write_bytes(gzip.decompress((out / mode / 'base-jit.bin.gz').read_bytes()))
                command(out, ['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64', jit], 'loaded-jit-disassembly')
            print(mode + ' KVM complete', flush=True)
    except Exception:
        packed(out / 'failure.log.gz', traceback.format_exc().encode())
        raise
    print(out, flush=True)

if __name__ == '__main__':
    main()
