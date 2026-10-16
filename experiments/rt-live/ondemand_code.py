#!/usr/bin/env python3
"""Dump the actual linked bodies, native bodies and aligned native callers."""
import argparse
import csv
import gzip
import io
import re
import subprocess
from pathlib import Path
from machine_code import instructions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['run', 'out', 'native']:
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    code = args.run / 'code'
    code.mkdir(exist_ok=True)
    with (args.out / 'functions.csv').open() as stream:
        roots = {r['function'] for r in csv.DictReader(stream)
                 if r['newly_linked'] == 'True'}
    native_symbols = {}
    for line in subprocess.check_output(
            ['llvm-nm-18', '-n', '--defined-only', str(args.native)], text=True).splitlines():
        cells = line.split()
        if len(cells) == 3 and cells[1] in ['t', 'T']:
            native_symbols[int(cells[0], 16)] = cells[2]
    counts, rows, calls = [], [], []

    def record(root, name, form, text, size=None, addresses=None):
        body = list(instructions(text))
        base = body[0][0] if body else 0
        counts.append(dict(root=root, function=name, form=form,
            symbol_present=bool(body), instructions=len(body), bytes=size if size is not None else
            sum(len(bytes.fromhex(raw)) for _, raw, _ in body)))
        for address, raw, instruction in body:
            target = ''
            encoded = bytes.fromhex(raw)
            if len(encoded) == 5 and encoded[0] in [0xe8, 0xe9]:
                destination = (address + 5 + int.from_bytes(
                    encoded[1:5], 'little', signed=True)) % 2**64
                target = (addresses or {}).get(destination,
                    native_symbols.get(destination, hex(destination)))
                calls.append(dict(root=root, caller=name, form=form,
                    offset=address-base, target=target,
                    compiled_internal=destination in (addresses or {})))
            rows.append(dict(root=root, function=name, form=form,
                offset=address-base, bytes=raw, instruction=instruction, target=target))

    for root in sorted(roots):
        prefix = args.run / 'kvm/compiled' / (root + '-first')
        exports = list(csv.DictReader(io.StringIO(
            gzip.decompress(Path(str(prefix) + '.exports.csv.gz').read_bytes()).decode())))
        jit = gzip.decompress(Path(str(prefix) + '.jit.gz').read_bytes())
        addresses = {int(r['address']): r['function'] for r in exports}
        names = set()
        for row in exports:
            name = row['function']
            if name == '__wk_load_component':
                continue
            names.add(name)
            offset, size = int(row['jit_offset']), int(row['jit_bytes'])
            binary = code / (root + '-jit-' + name + '.bin')
            binary.write_bytes(jit[offset:offset+size])
            text = subprocess.check_output(['objdump', '-D', '-b', 'binary',
                '-m', 'i386:x86-64', '--insn-width=16',
                '--adjust-vma=' + row['address'], str(binary)], text=True)
            binary.with_suffix('.asm.gz').write_bytes(gzip.compress(text.encode()))
            record(root, name, 'jit', text, size, addresses)
        names.update(r['target'] for r in calls if r['root'] == root and
                     r['form'] == 'jit' and r['target'] in native_symbols.values())
        for name in sorted(names):
            text = subprocess.check_output(['objdump', '-d', '--insn-width=16',
                '--disassemble=' + name, str(args.native)], text=True)
            (code / (root + '-native-' + name + '.asm.gz')).write_bytes(
                gzip.compress(text.encode()))
            record(root, name, 'native', text)

    # Decode instruction boundaries before crediting caller edges. A raw E8
    # byte inside another instruction is not a call site.
    caller = ''
    callers = []
    process = subprocess.Popen(['objdump', '-d', '--insn-width=16', str(args.native)],
                               stdout=subprocess.PIPE, text=True)
    for line in process.stdout:
        label = re.match(r'^[0-9a-f]+ <([^>]+)>:', line)
        if label:
            caller = label[1]
        for address, raw, instruction in instructions(line):
            target = re.search(r'<([^>]+)>', instruction)
            if target and target[1] in roots and re.match(r'(call|jmp)\s', instruction):
                callers.append(dict(function=target[1], caller=caller,
                    address=hex(address), bytes=raw, instruction=instruction))
    assert process.wait() == 0
    for name in sorted({r['caller'] for r in callers}):
        text = subprocess.check_output(['objdump', '-d', '--insn-width=16',
            '--disassemble=' + name, str(args.native)], text=True)
        (code / ('caller-' + name + '.asm.gz')).write_bytes(gzip.compress(text.encode()))
    for name, data in [('code-counts', counts), ('instructions', rows),
                       ('calls', calls), ('native-callers', callers)]:
        assert data, name
        with (args.out / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / (name + '.csv')).stat().st_size <= 1_000_000
    print('New roots', len(roots), 'instructions', len(rows), 'aligned callers', len(callers))


if __name__ == '__main__':
    main()
