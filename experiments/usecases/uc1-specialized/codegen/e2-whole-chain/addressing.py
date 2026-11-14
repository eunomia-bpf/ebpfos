"""How the compiled bodies reach their data, for the functions the ratio covers.

An image whose code is copied per program cannot keep the native RIP-relative
load: a copy at another address would load the wrong place. Each such site
therefore becomes an absolute address in a register first. This counts those
sites and the instructions they add, for the read chain, the fork chain, and
the image as a whole, in the two images the boots ran.

usage: addressing.py NATIVE AOT [--out DIR]
       addressing.py --objects TREE/units [--out DIR]
"""
import argparse
import collections
import json
import re
import subprocess
import struct
import sys
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
from tools.aot.elf import ELF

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


def address_folds(path):
    """Static candidates, not emitted folds: preserve other entries and relocations."""
    image = ELF(path, machine=247)
    relocations = {}
    for index, section in enumerate(image.sections):
        if section.header[1] not in (4, 9):
            continue
        for offset, info, *_ in image.relocation_entries(index):
            relocations.setdefault(section.header[7], {}).setdefault(offset, []).append(info)
    rows = []
    for _, name, section, start, size in image.functions():
        code = image.sections[section].data[start:start+size]
        insns = list(struct.iter_unpack('<BBhi', code))
        entries = set()
        index = 0
        while index < len(insns):
            op, regs, off, imm = insns[index]
            if op & 7 in (5, 6) and op & 0xf0 not in (0x80, 0x90, 0xe0):
                entries.add(index + 1 + (imm if op == 0x06 else off))
            index += 2 if op == 0x18 else 1
        counts = collections.Counter()
        index = 0
        while index + 2 < len(insns):
            op, regs, off, imm = insns[index]
            if op != 0x18:
                index += 1
                continue
            load, operands, displacement, _ = insns[index+2]
            register = regs & 15
            if (load & 7 == 1 and load & 0xe0 in (0x60, 0x80)
                    and operands & 15 == register and operands >> 4 == register):
                counts['overwrite_load_pairs'] += 1
                if index+2 in entries:
                    counts['load_is_branch_target'] += 1
                else:
                    # Symbolic values need a link relocation; a zero placeholder
                    # is not evidence that their address fits a displacement.
                    symbolic = bool(regs >> 4) or start+8*index in relocations.get(section, ())
                    if symbolic:
                        counts['symbolic_candidates'] += 1
                        width = {0: 32, 8: 16, 16: 8, 24: 64}[load & 0x18]
                        kind = 'signed' if load & 0xe0 == 0x80 else 'unsigned'
                        counts[f'symbolic_{kind}_{width}'] += 1
                        counts['symbolic_nonzero_load_offset'] += displacement != 0
                        records = relocations.get(section, {}).get(start+8*index, ())
                        counts['symbolic_with_relocation'] += bool(records)
                        counts['symbolic_pseudo_without_relocation'] += not bool(records)
                        if records:
                            targets = [image.symbols[info >> 32] for info in records]
                            counts['symbolic_weak_binding'] += any(t[1] >> 4 == 2 for t in targets)
                            counts['symbolic_undefined_target'] += any(t[3] == 0 for t in targets)
                            counts['symbolic_nonzero_visibility'] += any(t[2] & 3 for t in targets)
                            for form in {info & 0xffffffff for info in records}:
                                counts[f'symbolic_relocation_type_{form}'] += 1
                    else:
                        value = ((insns[index+1][3] & 0xffffffff) << 32) | (imm & 0xffffffff)
                        value = (value + displacement) & ((1 << 64)-1)
                        signed = value if value < 1 << 63 else value - (1 << 64)
                        counts['literal_disp32_candidates' if -(1 << 31) <= signed < 1 << 31
                               else 'literal_out_of_range'] += 1
            index += 2
        if counts:
            rows.append(dict(function=name, **counts))
    return dict(object=str(path), functions=rows)


def folding_report(root):
    paths = sorted(root.glob('*/program.o'))
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        objects = list(pool.map(address_folds, paths))
    total = collections.Counter()
    for obj in objects:
        for row in obj['functions']:
            total.update({key: value for key, value in row.items() if key != 'function'})
    return dict(objects_scanned=len(paths), totals=dict(total),
                objects=[obj for obj in objects if obj['functions']],
                limits='Adjacent same-register loads only; direct branch targets excluded. Indirect entries, exception continuations and symbolic relocation/range handling remain implementation obligations. No code is changed, and no speedup or equivalence is measured.')


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('native', type=Path, nargs='?')
    parser.add_argument('aot', type=Path, nargs='?')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--objects', type=Path, help='scan retained unit program.o files for address-load folds')
    args = parser.parse_args()
    if args.objects:
        result = folding_report(args.objects)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out/'address-folding.json').write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps({key:value for key,value in result.items() if key != 'objects'}))
        return
    if not args.native or not args.aot:
        parser.error('native and aot images are required without --objects')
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
