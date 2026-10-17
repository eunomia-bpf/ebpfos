#!/usr/bin/env python3
"""Build a exported-reference control and execute separate native/JIT KVM boots."""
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
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
KERNEL = ROOT / '.build/kvm-test-kernel-x86_64'
HEADERS = ROOT / 'results/proto-active-helper-rebind-20261011-03/headers-and-build-source.tar.gz'
SOURCES = ('abi.h', 'body.h', 'step.h', 'object.h', 'Makefile', 'probe.c',
           'component.c', 'replacement.c', 'control.cpp', 'run.py')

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
    parser.add_argument('--headers', type=Path, default=HEADERS)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir()
    work = out / 'work'
    work.mkdir()
    for name in SOURCES:
        packed(out / (name + '.gz'), (HERE / name).read_bytes())
    spec = importlib.util.spec_from_file_location('transport', ROOT / 'experiments/proto/archive/native-abi/percpu-gs-origin/run.py')
    packed(out / 'transport-run.py.gz', Path(spec.origin).read_bytes())
    transport = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transport)
    try:
        source = work / 'source'
        source.mkdir()
        with tarfile.open(args.headers, 'r:gz') as archive:
            archive.extractall(source, filter='data')
        packed(out / 'header-input.json.gz', json.dumps(dict(path=str(args.headers), revision='b809cfaaf37b')).encode())
        prepared = work / 'prepared'
        prepared.mkdir()
        for entry in KERNEL.iterdir():
            if entry.name not in ('Makefile', 'source', 'include', '.config'):
                (prepared / entry.name).symlink_to(entry)
        shutil.copytree(KERNEL / 'include', prepared / 'include', symlinks=True)
        shutil.copyfile(KERNEL / '.config', prepared / '.config')
        (prepared / 'source').symlink_to(source)
        module = work / 'module'
        module.mkdir()
        for name in ('abi.h', 'body.h', 'step.h', 'Makefile', 'probe.c'):
            shutil.copyfile(HERE / name, module / name)
        command(out, ['gcc', '--version'], 'native-compiler')
        command(out, ['make', '-s', '-C', source, 'O=' + str(prepared), 'M=' + str(module), '-j2', 'modules'], 'module-build')
        command(out, ['objdump', '-dr', module / 'probe.o'], 'native-disassembly')
        common = ['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3', '-I/usr/include/x86_64-linux-gnu']
        for name, fixture, defines in [('component', 'component.c', []), ('candidate-a', 'replacement.c', []), ('candidate-b', 'replacement.c', ['-DHELPER_B'])]:
            command(out, [*common, *defines, '-c', HERE / fixture, '-o', work / (name + '.o')], name + '-build')
            command(out, [*common, *defines, '-S', '-emit-llvm', HERE / fixture, '-o', work / (name + '.ll')], name + '-ir')
            command(out, ['llvm-objdump-18', '-dr', work / (name + '.o')], name + '-disassembly')
            for suffix in ('.o', '.ll'):
                packed(out / (name + suffix + '.gz'), (work / (name + suffix)).read_bytes())
        command(out, ['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include', HERE / 'control.cpp', '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-pthread', '-o', work / 'control'], 'control-build')
        command(out, ['clang++-18', '--version'], 'bpf-compiler')
        command(out, ['qemu-system-x86_64', '--version'], 'qemu')
        for name, path in [('probe.ko', module / 'probe.ko'), ('control', work / 'control'), ('image-config', KERNEL / '.config'), ('image-compile.h', KERNEL / 'include/generated/compile.h')]:
            packed(out / (name + '.gz'), path.read_bytes())
        for mode in ('native', 'compiled'):
            files = {'control': work / 'control'}
            if mode == 'native':
                files['probe.ko'] = module / 'probe.ko'
            if mode == 'compiled':
                files.update({name + '.o': work / (name + '.o') for name in ('component', 'candidate-a', 'candidate-b')})
            launch = '/control ' + mode + ' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            if mode == 'native':
                launch = '/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1\necho $? > /output/insmod.rc\n' + launch
            transport.guest(out, work, KERNEL / 'arch/x86/boot/bzImage', files, launch, mode)
            for name in (('insmod', 'control') if mode == 'native' else ('control',)):
                if gzip.decompress((out / mode / (name + '.rc.gz')).read_bytes()).strip() != b'0':
                    raise RuntimeError(mode + ' ' + name + ' failed')
            print(mode + ' KVM complete', flush=True)
    except Exception:
        packed(out / 'failure.log.gz', traceback.format_exc().encode())
        raise
    print(out, flush=True)

if __name__ == '__main__':
    main()
