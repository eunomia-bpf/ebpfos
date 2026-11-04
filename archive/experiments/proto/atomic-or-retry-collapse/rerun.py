#!/usr/bin/env python3
"""Correct the execution-only harness; reuse the unchanged admitted objects."""
import argparse
import gzip
import tarfile
from pathlib import Path
from run import HERE, ROOT, CANONICAL, packed, invoke, guest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', type=Path,
                        default=ROOT / '.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage')
    args = parser.parse_args()
    prior, out = args.prior.resolve(), args.out.resolve()
    out.mkdir()
    work = out / 'work'
    work.mkdir()
    for name in ['run.py', 'rerun.py', 'execute.cpp']:
        packed(out / (name + '.gz'), (HERE / name).read_bytes())
    native = []
    for name in ['irq_work_claim', 'ring_buffer_record_off']:
        obj = work / (name + '-native.o')
        obj.write_bytes(gzip.decompress((prior / (obj.name + '.gz')).read_bytes()))
        native.append(obj)
    for i in [3, 7]:
        (work / f'{i}.o').write_bytes(gzip.decompress((prior / f'{i}.o.gz').read_bytes()))
    invoke(out, ['clang++-18', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
                 '-I', ROOT / 'kernel/tools/include', HERE / 'execute.cpp', *native,
                 CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd',
                 '-pthread', '-o', work / 'executor'], 'executor-build')
    dispatch = work / 'execute-dispatch'
    dispatch.write_text('#!/bin/busybox sh\ncase "$1" in\n'
                        '*/3.o) /executor "$1" irq_work_claim;;\n'
                        '*/7.o) /executor "$1" ring_buffer_record_off;;\nesac\n')
    dispatch.chmod(0o755)
    members = guest(out, work, ids=[3, 7], execute=dispatch, label='exec-', image=args.image.resolve())
    for name, data in members.items():
        packed(out / 'executions' / (name + '.gz'), data)
    with tarfile.open(out / 'work.tar.gz', 'w:gz') as archive:
        archive.add(work, arcname='work')
    for i in [3, 7]:
        assert members[str(i) + '.rc'].strip() == b'0', 'Execution failed: ' + str(i)
    print('Corrected native/JIT controls complete; objects unchanged', flush=True)


if __name__ == '__main__':
    main()
