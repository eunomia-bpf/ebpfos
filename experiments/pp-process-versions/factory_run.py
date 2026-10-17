#!/usr/bin/env python3
"""Rebase the retained RT ready set and run file-owned mmap policies in KVM."""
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
    for name in ['work', 'out', 'image-run', 'baseline-image-run', 'baseline-run']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--memory-component', action='store_true')
    p.add_argument('--vma-types', type=Path, help='retained VMA type header (gzip) for the selected image')
    a = p.parse_args()
    if a.memory_component and not a.vma_types:
        p.error('--memory-component requires --vma-types')
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, body):
        (out/(name+'.gz')).write_bytes(gzip.compress(body))

    try:
        for name in ['factory_run.py', 'factory_report.py', 'fork_report.py', 'field_report.py',
                     'integrated_report.py', 'three_policy_report.py', 'aligned_report.py', 'file_report.py',
                     'integrated_image_report.py']:
            pack(name, (HERE/name).read_bytes())
        for name in ['bzImage', 'vmlinux']:
            (work/name).write_bytes(gzip.decompress((a.image_run/(name+'.gz')).read_bytes()))
        (work/'baseline-vmlinux').write_bytes(gzip.decompress((a.baseline_image_run/'vmlinux.gz').read_bytes()))
        for name in ['controller', 'manager.o', 'scheduler-load', 'image-link-allocated',
                     'field-relocate-allocated', 'entry-abi', 'entry-points-emitted', 'shared-export.o']:
            (work/name).write_bytes(gzip.decompress((a.baseline_run/(name+'.gz')).read_bytes()))
            (work/name).chmod(0o755)
        (work/'field.o').write_bytes(gzip.decompress((a.baseline_run/'aligned.o.gz').read_bytes()))
        sys.path.insert(0, str(ROOT/'experiments/rt-live'))
        from machine_code import instructions
        prefixes = []
        for label, path in [('before', work/'baseline-vmlinux'), ('after', work/'vmlinux')]:
            command = list(map(str, ['objdump', '-d', '--insn-width=16', '--disassemble=__split_vma', path]))
            r = subprocess.run(command, capture_output=True)
            pack(label+'-split-caller.log', json.dumps(dict(argv=command, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
            r.check_returncode()
            prefix = bytearray()
            for address, raw, instruction in instructions(r.stdout.decode()):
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
                   '--runtime', a.baseline_run, '--field-policy', work/'field.o', '--shared-export', work/'shared-export.o',
                   '--fork-views', '--factory-views']
        if a.memory_component:
            command += ['--memory-component', '--vma-types', a.vma_types.resolve()]
        subprocess.run(list(map(str, command)), check=True)
        for name in ['fork-inputs.json', 'factory-inputs.json']:
            pack(name, json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('factory-failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
