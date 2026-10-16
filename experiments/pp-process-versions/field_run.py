#!/usr/bin/env python3
"""Prepare a typed policy and reuse the selected RT integration workload."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image-run', 'baseline-run', 'baseline-image-run']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, body):
        (out/(name+'.gz')).write_bytes(gzip.compress(body))

    def run(label, args):
        args = list(map(str, args))
        r = subprocess.run(args, capture_output=True)
        pack(label+'.log', json.dumps(dict(argv=args, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
        if r.returncode:
            raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2400:])
        return r.stdout

    try:
        for name in ['field_run.py', 'type_header.cpp', 'field_policy.bpf.c', 'field_policy.h']:
            pack(name, (HERE/name).read_bytes())
        for name in ['bzImage', 'vmlinux']:
            (work/name).write_bytes(gzip.decompress((a.image_run/(name+'.gz')).read_bytes()))
        (work/'baseline-vmlinux').write_bytes(gzip.decompress((a.baseline_image_run/'vmlinux.gz').read_bytes()))
        for name in ['controller', 'manager.o', 'scheduler-load', 'image-link-allocated',
                     'field-relocate-allocated', 'entry-abi', 'entry-points-emitted']:
            (work/name).write_bytes(gzip.decompress((a.baseline_run/(name+'.gz')).read_bytes()))
            (work/name).chmod(0o755)
        lib = '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'
        run('header-tool-build', ['clang++-18', '-O2', '-I', ROOT/'kernel/tools/lib', HERE/'type_header.cpp',
                                   lib, '-lelf', '-lz', '-lzstd', '-o', work/'type-header'])
        header = run('type-header', [work/'type-header', work/'vmlinux', 'vm_area_struct'])
        (work/'vma-types.h').write_bytes(header)
        pack('vma-types.h', header)
        run('policy-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', '-I', work,
                             '-c', HERE/'field_policy.bpf.c', '-o', work/'field.o'])
        pack('field.o', (work/'field.o').read_bytes())
        run('policy-bytecode', ['llvm-objdump-18', '-dr', work/'field.o'])
        # Preserve the unchanged ordinary may_split caller through its call.
        sys.path.insert(0, str(ROOT/'experiments/rt-live'))
        from machine_code import instructions
        prefixes = []
        for label, path in [('before', work/'baseline-vmlinux'), ('after', work/'vmlinux')]:
            assembly = run(label+'-split-caller', ['objdump', '-d', '--insn-width=16', '--disassemble=__split_vma', path])
            prefix = bytearray()
            for address, raw, instruction in instructions(assembly.decode()):
                prefix.extend(bytes.fromhex(raw))
                if instruction.startswith('call'):
                    break
            prefixes.append(prefix.hex())
        assert prefixes[0] == prefixes[1] and prefixes[0]
        pack('call-prefix-comparison.json', json.dumps(dict(before=prefixes[0], after=prefixes[1], unchanged=True)).encode())
        command = [sys.executable, HERE/'integrated_run.py', '--work', work/'integration', '--out', out,
                   '--image', work/'bzImage', '--vmlinux', work/'vmlinux', '--baseline-image', work/'baseline-vmlinux',
                   '--manifest', a.baseline_run/'current-functions.json.gz', '--rt-controller', work/'controller',
                   '--rt-manager', work/'manager.o', '--scheduler-load', work/'scheduler-load', '--tools', work,
                   '--runtime', a.baseline_run, '--field-policy', work/'field.o']
        # Stream progress; the called runner retains each command and failure.
        subprocess.run(list(map(str, command)), check=True)
        pack('field-inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('field-failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
