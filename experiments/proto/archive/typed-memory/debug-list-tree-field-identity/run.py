#!/usr/bin/env python3
"""Focused host compiler diagnostics. No guest execution or admission claim."""
import argparse
import gzip
import json
import resource
import shlex
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')


def packed(path, data):
    with gzip.open(path, 'wb') as f:
        f.write(data)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--resume', action='store_true')
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=args.resume)
    work = out / 'work'
    work.mkdir(exist_ok=args.resume)
    sources = out / 'sources'
    sources.mkdir(exist_ok=True)
    for name in ['run.py', 'analyze.cpp', 'inspect.cpp', 'btf_image.h',
                 'functions.txt', 'input-sites.csv']:
        packed(sources / (name + '.gz'), (HERE / name).read_bytes())

    def command(argv, name):
        argv = list(map(str, argv))
        start = time.monotonic()
        r = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        record = dict(argv=argv, rc=r.returncode, seconds=time.monotonic()-start,
                      child_peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        packed(out / (name + '.gz'), (json.dumps(record) + '\n').encode() + r.stdout)
        if r.returncode:
            raise RuntimeError(name + ': ' + r.stdout.decode()[-3000:])
        return r.stdout

    command(['clang++-18', '--version'], 'compiler')
    flags = shlex.split(subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs',
        'core', 'irreader', 'analysis']).decode())
    command(['clang++-18', '-O2', *flags, '-std=c++17',
             '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include/uapi',
             HERE / 'analyze.cpp', CANONICAL / 'libbpf-current-cc0b.a',
             '-lelf', '-lz', '-lzstd', '-o', work / 'analyze'], 'build')
    command([work / 'analyze', CANONICAL / 'linked-ir.bc', CANONICAL / 'vmlinux.btf',
             HERE / 'input-sites.csv', work / 'sites.tsv', work / 'claims.tsv'], 'analyze')
    for name in ['sites', 'claims']:
        packed(out / (name + '.tsv.gz'), (work / (name + '.tsv')).read_bytes())
    command(['clang++-18', '-O2', *flags, '-std=c++17', HERE / 'inspect.cpp',
             '-o', work / 'inspect'], 'inspect-build')
    command([work / 'inspect', CANONICAL / 'linked-ir.bc'], 'inspect')
    for name in ['run.py', 'analyze.cpp', 'inspect.cpp', 'btf_image.h',
                 'functions.txt', 'input-sites.csv']:
        packed(out / (name + '.gz'), (HERE / name).read_bytes())
    print('Host diagnostic complete; raw compressed. No KVM or BPF load.')


if __name__ == '__main__':
    main()
