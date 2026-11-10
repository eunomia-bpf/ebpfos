"""How a body gets at a global's value: immediate, RIP-relative, or absolute.

Native code with full LTO folds a constant global into an immediate, and reads
a variable one through a RIP-relative operand. A printed copy cannot do the
first if the global is not provably constant in its own view, and cannot do the
second at another address, so it materializes the address with `movabs` and
dereferences it. This counts those three forms per function, so body growth
can be attributed to a load form instead of to "loads" in general.

usage: dataloads.py NATIVE AOT [FUNCTION...] [--out DIR]
"""
import argparse
import collections
import json
import re
import subprocess
from pathlib import Path

def reachable(entries, root='__x64_sys_pread64'):
    """The functions the compiled entry actually inlines, from its own record.

    A hand-written list is how this directory once measured `filemap_read` as
    part of a chain it is not in. The entry's source origins are the authority
    for membership, so derive from them.
    """
    record = json.loads(entries.read_text())
    origins = record[0]['scope_records'][root]['source_origins'][root]
    return tuple([root] + [item['name'] for item in origins['inlined']])


# READ is derived from the compiler's own reachability record when
# --entries is given; FORK has no such record and stays explicit.
READ_ENTRIES = None
READ = ()


def read_chain(entries):
    """Fill READ from a --entries path, if one was supplied."""
    global READ
    if entries:
        READ = reachable(Path(entries))


FORK = ('copy_process', 'dup_task_struct', 'copy_mm', 'copy_files', 'copy_fs',
        'copy_sighand', 'copy_namespaces', 'copy_creds', 'copy_thread',
        'sched_fork', 'cgroup_can_fork', 'pidfd_prepare', 'alloc_pid', 'copy_signal')
# A movabs is an address when the register it fills is then dereferenced.
DEREF = re.compile(r'\((?:%r[a-z0-9]+|%[a-z0-9]+)\)')


def symbols(path):
    rows = subprocess.check_output(['llvm-nm-18', '--defined-only', '-S', str(path)],
                                   text=True)
    found = {}
    for row in rows.splitlines():
        parts = row.split()
        if len(parts) == 4 and parts[2] in 'tTwW' and int(parts[1], 16):
            found.setdefault(parts[3], (int(parts[0], 16), int(parts[1], 16)))
    return found


def body(path, start, size):
    text = subprocess.check_output(
        ['llvm-objdump-18', '-d', '--no-show-raw-insn',
         '--start-address=' + hex(start), '--stop-address=' + hex(start + size),
         str(path)], text=True, errors='replace')
    rows = []
    for line in text.splitlines():
        head, colon, body_text = line.partition(':')
        if not colon or not re.fullmatch(r'[0-9a-f]{8,16}', head.strip()):
            continue
        rows.append(body_text.strip())
    return rows


def classify(rows):
    """Counts of the three ways a body reaches a global's value."""
    found = collections.Counter()
    for index, text in enumerate(rows):
        # objdump appends "# imm = 0x..." to a movabs; it is not an operand.
        text = text.split('#')[0].strip()
        words = text.split()
        if not words:
            continue
        mnemonic = words[0]
        if mnemonic.startswith('movabs'):
            # AT&T order is source, destination: the register the move
            # fills is the last operand.
            register = words[-1].rstrip(',') if len(words) > 1 else ''
            following = ' '.join(rows[index + 1:index + 3])
            if register and DEREF.search(following) and register in following:
                found['absolute address, then load'] += 1
            else:
                found['immediate constant'] += 1
        elif '(%rip)' in text:
            found['rip relative'] += 1
    return found


def scan(path, functions):
    table, out = symbols(path), {}
    for name in functions:
        if name not in table:
            continue
        start, size = table[name]
        rows = body(path, start, size)
        found = classify(rows)
        out[name] = dict(instructions=len(rows), bytes=size,
                         immediate=found['immediate constant'],
                         rip_relative=found['rip relative'],
                         absolute_load=found['absolute address, then load'])
    return out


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
    result = {}
    read_chain(args.entries)
    groups = [('read', READ), ('fork', FORK)]
    if args.functions:
        groups = [('named', tuple(args.functions))]
    for label, functions in groups:
        native, aot = scan(args.native, functions), scan(args.aot, functions)
        rows = {}
        for name in sorted(set(native) | set(aot)):
            rows[name] = dict(native=native.get(name), aot=aot.get(name))
        totals = {}
        for side in ('native', 'aot'):
            source = native if side == 'native' else aot
            totals[side] = dict(
                functions=len(source),
                instructions=sum(v['instructions'] for v in source.values()),
                immediate=sum(v['immediate'] for v in source.values()),
                rip_relative=sum(v['rip_relative'] for v in source.values()),
                absolute_load=sum(v['absolute_load'] for v in source.values()))
        result[label] = dict(functions=rows, totals=totals)
    print(json.dumps(result, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'dataloads.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
