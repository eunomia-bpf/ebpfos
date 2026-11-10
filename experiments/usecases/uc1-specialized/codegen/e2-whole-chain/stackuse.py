"""Stack traffic and frame size of a body: the cost of giving up frame pointers.

The compiled bodies keep a frame pointer and spill live values to fixed stack
slots, so a hot body pays extra stores, extra loads and a larger frame. This
measures that directly per function: frame adjustment, stores to and loads
from the frame, and instructions whose operand is an rbp- or rsp-relative
slot.

usage: stackuse.py NATIVE AOT [FUNCTION...] [--out DIR]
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
SLOT = re.compile(r'\((?:%r(?:bp|sp)|%[er]sp|%rbp)\)')
ADJUST = re.compile(r'(subq|addq)\s+\$0x[0-9a-f]+, %rsp')


def symbols(path):
    rows = subprocess.check_output(['llvm-nm-18', '--defined-only', '-S', str(path)],
                                   text=True)
    found = {}
    for row in rows.splitlines():
        parts = row.split()
        if len(parts) == 4 and parts[2] in 'tTwW' and int(parts[1], 16):
            found.setdefault(parts[3], (int(parts[0], 16), int(parts[1], 16)))
    return found


def scan(path, functions):
    table, out = symbols(path), {}
    for name in functions:
        if name not in table:
            continue
        start, size = table[name]
        text = subprocess.check_output(
            ['llvm-objdump-18', '-d', '--no-show-raw-insn',
             '--start-address=' + hex(start), '--stop-address=' + hex(start + size),
             str(path)], text=True, errors='replace')
        rows = []
        for line in text.splitlines():
            head, colon, body = line.partition(':')
            if not colon or not re.fullmatch(r'[0-9a-f]{8,16}', head.strip()):
                continue
            rows.append(body.split('#')[0].strip())
        frame = 0
        stores = loads = frame_pointer = 0
        for text_row in rows:
            words = text_row.split()
            if not words:
                continue
            mnemonic = words[0]
            if SLOT.search(text_row):
                if mnemonic.startswith('mov') and len(words) > 2:
                    # AT&T: source, destination. A slot as destination is a store.
                    if SLOT.search(words[-1]):
                        stores += 1
                    else:
                        loads += 1
                elif mnemonic.startswith(('push', 'pop')) is False and mnemonic.startswith('mov'):
                    loads += 1
            if mnemonic == 'pushq' and len(words) > 1 and words[1].rstrip(',') == '%rbp':
                frame_pointer = 1
            adjust = ADJUST.search(text_row)
            if adjust and mnemonic == 'subq':
                value = int(adjust.group(0).split('$')[1].split(',')[0], 16)
                frame = max(frame, value)
        out[name] = dict(instructions=len(rows), bytes=size, frame_bytes=frame,
                         frame_pointer=frame_pointer, frame_stores=stores,
                         frame_loads=loads)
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
    read_chain(args.entries)
    groups = [('read', READ), ('fork', FORK)]
    if args.functions:
        groups = [('named', tuple(args.functions))]
    result = {}
    for label, functions in groups:
        native, aot = scan(args.native, functions), scan(args.aot, functions)
        rows = {name: dict(native=native.get(name), aot=aot.get(name))
                for name in sorted(set(native) | set(aot))}
        totals = {}
        for side in ('native', 'aot'):
            source = native if side == 'native' else aot
            totals[side] = dict(
                functions=len(source),
                instructions=sum(v['instructions'] for v in source.values()),
                frame_stores=sum(v['frame_stores'] for v in source.values()),
                frame_loads=sum(v['frame_loads'] for v in source.values()),
                frame_bytes=sum(v['frame_bytes'] for v in source.values()),
                with_frame_pointer=sum(v['frame_pointer'] for v in source.values()))
        result[label] = dict(functions=rows, totals=totals)
    print(json.dumps(result, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'stackuse.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
