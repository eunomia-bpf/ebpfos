"""How the compiled bodies reach their data, for the functions the ratio covers.

An image whose code is copied per program cannot keep the native RIP-relative
load: a copy at another address would load the wrong place. Each such site
therefore becomes an absolute address in a register first. This counts those
sites and the instructions they add, for the read chain, the fork chain, and
the image as a whole, in the two images the boots ran.

usage: addressing.py NATIVE AOT [--out DIR]
"""
import argparse
import collections
import json
import re
import subprocess
from pathlib import Path

READ = ('__x64_sys_pread64', 'ksys_pread64', 'vfs_read', 'rw_verify_area',
        'shmem_file_read_iter')
FORK = ('copy_process', 'dup_task_struct', 'copy_mm', 'copy_files', 'copy_fs',
        'copy_sighand', 'copy_namespaces', 'copy_creds', 'copy_thread',
        'sched_fork', 'cgroup_can_fork', 'pidfd_prepare', 'alloc_pid', 'copy_signal')


def symbols(path):
    rows = subprocess.check_output(['llvm-nm-18', '--defined-only', '-S', str(path)],
                                   text=True)
    found = {}
    for row in rows.splitlines():
        parts = row.split()
        if len(parts) == 4 and parts[2] in 'tTwW' and int(parts[1], 16):
            found.setdefault(parts[3], (int(parts[0], 16), int(parts[1], 16)))
    return found


def counts(path, functions):
    """Per function: total instructions, movabs, and RIP-relative operands."""
    table = symbols(path)
    total = collections.Counter()
    spans = [(name, *table[name]) for name in functions if name in table]
    if not spans:
        return total
    for name, start, size in spans:
        text = subprocess.check_output(
            ['llvm-objdump-18', '-d', '--no-show-raw-insn',
             '--start-address=' + hex(start), '--stop-address=' + hex(start + size),
             str(path)], text=True, errors='replace')
        rows = 0
        absolute = 0
        relative = 0
        for line in text.splitlines():
            head, colon, body = line.partition(':')
            if not colon or not re.fullmatch(r'[0-9a-f]{8,16}', head.strip()):
                continue
            rows += 1
            absolute += body.count('movabs')
            relative += body.count('(%rip)')
        total[name] = dict(instructions=rows, movabs=absolute, rip_relative=relative,
                           bytes=size)
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('native', type=Path)
    parser.add_argument('aot', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    result = {}
    for label, functions in (('read', READ), ('fork', FORK)):
        native = counts(args.native, functions)
        aot = counts(args.aot, functions)
        rows = {}
        for name in sorted(set(native) | set(aot)):
            n, a = native.get(name), aot.get(name)
            rows[name] = dict(native=n, aot=a)
        result[label] = dict(
            functions=rows,
            total=dict(
                native_instructions=sum(r['instructions'] for r in native.values()),
                aot_instructions=sum(r['instructions'] for r in aot.values()),
                native_movabs=sum(r['movabs'] for r in native.values()),
                aot_movabs=sum(r['movabs'] for r in aot.values()),
                native_rip=sum(r['rip_relative'] for r in native.values()),
                aot_rip=sum(r['rip_relative'] for r in aot.values()),
            ))
    result['images'] = {}
    for label, path in (('native', args.native), ('aot', args.aot)):
        size = subprocess.check_output(['size', '-A', str(path)], text=True)
        for line in size.splitlines():
            fields = line.split()
            if len(fields) > 1 and fields[0] == '.text':
                result['images'][label] = dict(text_bytes=int(fields[1], 16)
                                               if fields[1].startswith('0x')
                                               else int(fields[1]))
    print(json.dumps(result, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'addressing.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
