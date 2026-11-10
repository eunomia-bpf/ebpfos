"""Instruction classes of the compiled and Native bodies on the read and fork paths.

The earlier attribution attempt compared private-copy volume with the image gap
and did not explain it. This reads the actual machine code instead: for each
named function, disassemble the body in the Native image and in the image whose
bodies replace it, count instructions in total and by class, and report the
classes whose counts differ. Classes are mnemonic families of one operand
role, so a difference names the kind of work that changed rather than a count.

usage: bodies.py NATIVE AOT [FUNCTION...] [--out DIR]

The function list defaults to the two paths this lane measures: the read chain
reached from __x64_sys_pread64 and the process-creation path from
copy_process. Bodies come from the same two images the KVM boots used.
"""
import argparse
import collections
import csv
import json
import re
import subprocess
from pathlib import Path

# Mnemonic families, in the order they are reported. Each entry maps a family
# to the mnemonics it covers; anything else is 'other'.
FAMILIES = {
    'memory load': ('mov', 'movz', 'movs', 'movabs', 'lea', 'movzx', 'movsx',
                    'movsxd', 'pop', 'push', 'cmov', 'movups', 'movaps', 'movdqu'),
    'memory store': ('xchg',),
    'arithmetic': ('add', 'sub', 'adc', 'sbb', 'imul', 'mul', 'div', 'idiv',
                   'inc', 'dec', 'neg', 'not', 'and', 'or', 'xor', 'shl', 'shr',
                   'sar', 'sal', 'rol', 'ror', 'bswap', 'cqto', 'cltq', 'cltd'),
    'compare/test': ('cmp', 'test', 'bt'),
    'control flow': ('jmp', 'je', 'jne', 'jz', 'jnz', 'ja', 'jae', 'jb', 'jbe',
                     'jg', 'jge', 'jl', 'jle', 'js', 'jns', 'jo', 'jno', 'jp',
                     'jnp', 'jb', 'call', 'callq', 'ret', 'retq', 'loop'),
    'string/copy': ('rep', 'repe', 'repz', 'repne', 'repnz', 'movsb', 'movsq',
                    'stosb', 'stosq', 'lodsb', 'lodsq'),
    'barrier/atomic': ('lock', 'mfence', 'lfence', 'sfence', 'xadd', 'cmpxchg',
                       'stac', 'clac', 'clflush', 'clflushopt', 'prefetch'),
    'nop/padding': ('nop', 'int3', 'ud2', 'data16'),
}
OWNER = {mnemonic: family for family, names in FAMILIES.items() for mnemonic in names}
PREFIXES = {'rep', 'repe', 'repz', 'repne', 'repnz', 'lock', 'notrack', 'data16',
            'cs', 'ds', 'es', 'ss', 'fs', 'gs', 'bnd', 'rex', 'rex.w', 'addr32'}


def symbols(path):
    rows = subprocess.check_output(['llvm-nm-18', '--defined-only', '-S', str(path)],
                                   text=True)
    found = {}
    for row in rows.splitlines():
        parts = row.split()
        if len(parts) == 4 and parts[2] in 'tTwW' and int(parts[1], 16):
            found.setdefault(parts[3], (int(parts[0], 16), int(parts[1], 16)))
    return found


def disassemble(path):
    """(address -> mnemonic) for every instruction of the image."""
    found = {}
    with subprocess.Popen(['llvm-objdump-18', '-d', '--no-show-raw-insn',
                           '--no-leading-headers', str(path)],
                          stdout=subprocess.PIPE, text=True, errors='replace') as process:
        for line in process.stdout:
            head, colon, text = line.partition(':')
            if not colon:
                continue
            head = head.strip()
            if not re.fullmatch(r'[0-9a-f]{8,16}', head):
                continue
            words = text.split()
            while words and words[0] in PREFIXES:
                words = words[1:]
            if not words:
                continue
            name = words[0]
            if name.startswith('call') and name != 'call':
                name = 'call'
            found[int(head, 16)] = name
    return found


def classify(name):
    if name in OWNER:
        return OWNER[name]
    stem = re.sub(r'[bwlq]$', '', name)
    if stem in OWNER:
        return OWNER[stem]
    if name.startswith('j'):
        return 'control flow'
    if name.startswith('set'):
        return 'compare/test'
    if name.startswith('mov'):
        return 'memory load'
    if name.startswith('cmov'):
        return 'arithmetic'
    return 'other'


def classes(code, start, size):
    counts = collections.Counter()
    for address in range(start, start + size):
        mnemonic = code.get(address)
        if mnemonic is not None:
            counts[classify(mnemonic)] += 1
    return counts


def reachable(entries, root='__x64_sys_pread64'):
    """The functions the compiled entry actually inlines, from its own record.

    A hand-written list is how this directory once measured `filemap_read` as
    part of a chain it is not in. The entry's source origins are the authority
    for membership, so derive from them.
    """
    record = json.loads(entries.read_text())
    origins = record[0]['scope_records'][root]['source_origins'][root]
    return tuple([root] + [item['name'] for item in origins['inlined']])


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                    formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('native', type=Path)
    parser.add_argument('aot', type=Path)
    parser.add_argument('functions', nargs='*')
    parser.add_argument('--entries', type=Path,
                        help='package entries.json naming the chain')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    functions = args.functions or (reachable(args.entries) if args.entries else
                                   ['__x64_sys_pread64', 'vfs_read',
                                    'shmem_file_read_iter', 'rw_verify_area',
                                    'copy_process', 'dup_task_struct'])
    native_symbols, aot_symbols = symbols(args.native), symbols(args.aot)
    native_code, aot_code = disassemble(args.native), disassemble(args.aot)
    rows, summary = [], {}
    for function in functions:
        for image, symbol_table, code in (('native', native_symbols, native_code),
                                          ('aot', aot_symbols, aot_code)):
            if function not in symbol_table:
                summary.setdefault(function, {})[image] = 'absent'
                continue
            start, size = symbol_table[function]
            counts = classes(code, start, size)
            summary.setdefault(function, {})[image] = dict(
                bytes=size, instructions=sum(counts.values()),
                classes={name: counts[name] for name in sorted(counts) if counts[name]})
            for name in sorted(counts):
                if counts[name]:
                    rows.append(dict(function=function, image=image, instruction_class=name,
                                     count=counts[name]))
    for function, arms in summary.items():
        if not all(isinstance(arms.get(arm), dict) for arm in ('native', 'aot')):
            continue
        native, aot = arms['native'], arms['aot']
        arms['delta_instructions'] = aot['instructions'] - native['instructions']
        arms['ratio_instructions'] = (aot['instructions'] / native['instructions']
                                      if native['instructions'] else None)
        names = set(native['classes']) | set(aot['classes'])
        arms['delta_by_class'] = {name: aot['classes'].get(name, 0) - native['classes'].get(name, 0)
                                  for name in sorted(names)
                                  if aot['classes'].get(name, 0) != native['classes'].get(name, 0)}
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'bodies.json').write_text(json.dumps(
            dict(native=str(args.native), aot=str(args.aot), functions=summary), indent=2) + '\n')
        with (args.out / 'bodies.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=['function', 'image',
                                                        'instruction_class', 'count'],
                                    lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    main()
