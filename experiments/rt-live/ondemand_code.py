#!/usr/bin/env python3
"""Dump the actual linked bodies, native bodies and aligned native callers."""
import argparse
import csv
import gzip
import io
import json
import re
import struct
import subprocess
from pathlib import Path
from machine_code import instructions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['run', 'out', 'native']:
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--execution-image', type=Path,
                        help='Resolve JIT native calls in the actual L1 ELF; defaults to --native.')
    parser.add_argument('--include-cold-refusals', action='store_true',
                        help='Read admitted but unlinked bodies without giving them binding credit.')
    args = parser.parse_args()
    code = args.run / 'code'
    code.mkdir(exist_ok=True)
    updates = args.out / 'update-admissions.csv'
    applied = set()
    if updates.is_file():
        with updates.open() as stream:
            applied = {r['function'] for r in csv.DictReader(stream)
                       if r['arm'] == 'compiled' and r['applied'] == '1'}
    with (args.out / 'functions.csv').open() as stream:
        roots = {r['function']: r for r in csv.DictReader(stream)
                 if r['newly_linked'] == 'True' or r.get('updated') == 'True'
                 or r.get('retained_first') == 'True'
                 or r.get('retained_second') == 'True' or r['function'] in applied}
    cold_refused = set()
    if args.include_cold_refusals:
        for row in csv.DictReader(io.StringIO(gzip.decompress(
                (args.run / 'kvm/compiled/functions.csv.gz').read_bytes()).decode())):
            if row['load_first'] == '0' and row['cold_link'] not in ['', '0']:
                name = row['function']
                assert name not in roots
                roots[name] = dict(row, jit_version='1')
                cold_refused.add(name)
    observed_prefixes = {}
    native_symbols = {}
    for line in subprocess.check_output(
            ['llvm-nm-18', '-n', '--defined-only', str(args.native)], text=True).splitlines():
        cells = line.split()
        if len(cells) == 3 and cells[1] in ['t', 'T']:
            native_symbols[int(cells[0], 16)] = cells[2]
    execution_symbols = {}
    for line in subprocess.check_output(
            ['llvm-nm-18', '-n', '--defined-only', str(args.execution_image or args.native)], text=True).splitlines():
        cells = line.split()
        if len(cells) == 3 and cells[1] in ['t', 'T']:
            execution_symbols[int(cells[0], 16)] = cells[2]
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
            if (len(encoded) == 5 and encoded[0] in [0xe8, 0xe9]) or (len(encoded) == 2 and encoded[0] == 0xeb):
                destination = (address + len(encoded) + int.from_bytes(
                    encoded[1:], 'little', signed=True)) % 2**64
                image_symbols = execution_symbols if form.startswith('jit') or form == 'execution-native' else native_symbols
                target = (addresses or {}).get(destination,
                    image_symbols.get(destination, hex(destination)))
                calls.append(dict(root=root, caller=name, form=form,
                    offset=address-base, target=target,
                    compiled_internal=destination in (addresses or {})))
            rows.append(dict(root=root, function=name, form=form,
                offset=address-base, bytes=raw, instruction=instruction, target=target))

    selected_path = args.run / 'kvm/compiled/selected.csv.gz'
    selected = {r['function']: r for r in csv.DictReader(io.StringIO(
        gzip.decompress(selected_path.read_bytes()).decode()))} if selected_path.exists() else {}
    for root in sorted(roots):
        names = set()
        final_prefix = selected[root]['dump_prefix'] if root in selected else root + (
            '-second' if roots[root].get('jit_version', '1') == '2' else '-first')
        if root in cold_refused:
            # Cold resolution can fail because only the first graph lacks the
            # requested export. Read whichever actually dumped loaded graph
            # contains it; that observation still earns no binding credit.
            for suffix in ['-first', '-second']:
                candidate = root + suffix
                path = args.run / 'kvm/compiled' / (candidate + '.exports.csv.gz')
                if path.is_file():
                    exports = csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode()))
                    if any(row['function'] == root for row in exports):
                        final_prefix = candidate
                        break
        observed_prefixes[root] = final_prefix
        versions = [(root + '-first', 'jit-before'), (final_prefix, 'jit')] if roots[root].get('updated') == 'True' or root in applied else [(final_prefix, 'jit-unlinked' if root in cold_refused else 'jit')]
        for version, form in versions:
            prefix = args.run / 'kvm/compiled' / version
            exports = list(csv.DictReader(io.StringIO(
                gzip.decompress(Path(str(prefix) + '.exports.csv.gz').read_bytes()).decode())))
            jit = gzip.decompress(Path(str(prefix) + '.jit.gz').read_bytes())
            addresses = {int(r['address']): r['function'] for r in exports}
            for row in exports:
                name = row['function']
                if name == '__wk_load_component':
                    continue
                names.add(name)
                offset, size = int(row['jit_offset']), int(row['jit_bytes'])
                binary = code / (root + '-' + form + '-' + name + '.bin')
                binary.write_bytes(jit[offset:offset+size])
                text = subprocess.check_output(['objdump', '-D', '-b', 'binary',
                    '-m', 'i386:x86-64', '--insn-width=16',
                    '--adjust-vma=' + row['address'], str(binary)], text=True)
                binary.with_suffix('.asm.gz').write_bytes(gzip.compress(text.encode()))
                record(root, name, form, text, size, addresses)
        names.update(r['target'] for r in calls if r['root'] == root and
                     r['form'].startswith('jit') and r['target'] in execution_symbols.values())
        pending = sorted(names)
        dumped = set()
        while pending:
            name = pending.pop(0)
            if name in dumped:
                continue
            dumped.add(name)
            text = subprocess.check_output(['objdump', '-d', '--insn-width=16',
                '--disassemble=' + name, str(args.native)], text=True)
            native_bodies = [list(instructions(text))]
            (code / (root + '-native-' + name + '.asm.gz')).write_bytes(
                gzip.compress(text.encode()))
            record(root, name, 'native', text)
            if args.execution_image:
                text = subprocess.check_output(['objdump', '-d', '--insn-width=16',
                    '--disassemble=' + name, str(args.execution_image)], text=True)
                native_bodies.append(list(instructions(text)))
                (code / (root + '-execution-native-' + name + '.asm.gz')).write_bytes(
                    gzip.compress(text.encode()))
                record(root, name, 'execution-native', text)
            # A compiled body can inline a helper that the native compiler
            # leaves out of line. Include the direct native callees of the
            # compared bodies too; root-only counts would hide that work.
            # Keep this a one-hop census, not an unbounded native closure.
            if name in names:
                for native_body in native_bodies:
                    for _, _, instruction in native_body:
                        match = re.search(r'^call\s.*<([^>+]+)>', instruction)
                        if match and match[1] not in dumped:
                            pending.append(match[1])
            # Follow a straight-line native tail forwarder to its real body.
            # Do not present its four setup instructions as the whole slow path.
            body = list(instructions(text))
            if body and re.match(r'jmp\s', body[-1][2]) and all(
                    not re.match(r'(j\w*|call\w*|ret\w*)\s', instruction)
                    for _, _, instruction in body[:-1]):
                match = re.search(r'<([^>+]+)>', body[-1][2])
                if match and match[1] not in dumped:
                    pending.append(match[1])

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
        if args.execution_image:
            text = subprocess.check_output(['objdump', '-d', '--insn-width=16',
                '--disassemble=' + name, str(args.execution_image)], text=True)
            (code / ('caller-execution-' + name + '.asm.gz')).write_bytes(gzip.compress(text.encode()))
    for name, data in [('code-counts', counts), ('instructions', rows),
                       ('calls', calls), ('native-callers', callers)]:
        # A leaf graph can have no direct transfer edges. Native callers may
        # also inline a source body or reach it indirectly. Preserve either
        # empty table rather than inventing an edge or rejecting the dump.
        empty_columns = {
            'calls': ['root', 'caller', 'form', 'offset', 'target', 'compiled_internal'],
            'native-callers': ['function', 'caller', 'address', 'bytes', 'instruction'],
        }
        assert data or name in empty_columns, name
        columns = (list(data[0]) if data else
                   empty_columns[name])
        with (args.out / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / (name + '.csv')).stat().st_size <= 1_000_000
    register_mentions(args, roots, rows, observed_prefixes)
    print('Selected roots', len(roots), 'instructions', len(rows), 'aligned callers', len(callers))


def register_mentions(args, roots, machine, observed_prefixes):
    """Read descriptor fields as data; do not execute or rewrite bytecode."""
    current_path = args.run / 'current-functions.json.gz'
    current = json.loads(gzip.decompress(current_path.read_bytes())) if current_path.exists() else []
    objects = {r['function']: Path(r['object']) for r in current}
    if any(name not in objects for name in roots):
        # Unlinked roots are intentionally absent from the canonical binding
        # manifest. Follow the actual observed graph's input receipt instead.
        inputs = json.loads(gzip.decompress(
            (args.run / 'kvm/input-files.json.gz').read_bytes()))
        snapshots = json.loads(gzip.decompress(
            (args.run / 'kvm/snapshots.json.gz').read_bytes()))
        offers = {row['function']: row for snapshot in snapshots for row in snapshot
                  if row.get('status') == 'emitted'}
        for name in roots:
            if name not in objects:
                row = offers[name]
                key = 'next_object' if observed_prefixes[name].endswith('-second') else 'object'
                objects[name] = Path(inputs[Path(row.get(key, row['object'])).name])
    counts, descriptors = [], []
    registers = [(6, 'rbx', ['%rbx', '%ebx', '%bx', '%bl', '%bh']),
                 (7, 'r13', ['%r13']), (8, 'r14', ['%r14']), (9, 'r15', ['%r15'])]
    for name in sorted(roots):
        data = objects[name].read_bytes()
        assert data[:6] == b'\x7fELF\x02\x01'
        header = struct.unpack_from('<16sHHIQQQIHHHHHH', data)
        sections = [struct.unpack_from('<IIQQQQIIQQ', data, header[6]+header[11]*i)
                    for i in range(header[12])]
        names = sections[header[13]]
        strings = data[names[4]:names[4]+names[5]]
        named = {strings[s[0]:strings.index(0, s[0])].decode(): s for s in sections}
        symbols = named['.symtab']
        names = sections[symbols[6]]
        strings = data[names[4]:names[4]+names[5]]
        body = None
        for offset in range(symbols[4], symbols[4]+symbols[5], symbols[9]):
            text, info, _, section, value, size = struct.unpack_from('<IBBHQQ', data, offset)
            if info & 15 == 2 and strings[text:strings.index(0, text)].decode() == name:
                start = sections[section][4] + value
                body = data[start:start+size]
        assert body is not None and len(body) % 8 == 0, name
        insns = [struct.unpack_from('<BBhi', body, i) for i in range(0, len(body), 8)]
        sidecars = set()
        for i, (opcode, packed, offset, immediate) in enumerate(insns):
            # Existing L1 sidecar marker followed by the existing KOperation
            # call marker. The nibbles are payload bits here, not registers.
            if (opcode == 0xb7 and packed >> 4 == 3 and i+1 < len(insns)
                    and insns[i+1][0] == 0x85 and insns[i+1][1] >> 4 == 4):
                sidecars.add(i)
                descriptors.append(dict(function=name, bpf_instruction=i,
                    encoded_dst_nibble=packed & 15, encoded_src_nibble=packed >> 4,
                    payload=(packed & 15) | ((offset & 0xffff) << 4) |
                            ((immediate & 0xffffffff) << 20),
                    call_id=insns[i+1][3], bytes=body[i*8:(i+2)*8].hex()))
        for bpf, x86, aliases in registers:
            raw = sum(bpf in [x[1] & 15, x[1] >> 4] for x in insns)
            ordinary = sum(bpf in [x[1] & 15, x[1] >> 4]
                           for i, x in enumerate(insns) if i not in sidecars)
            refs = [r for r in machine if r['root'] == r['function'] == name
                    and r['form'] in ['jit', 'jit-unlinked'] and
                    any(alias in r['instruction'] for alias in aliases)]
            unused = len(refs) == 2 and all(
                r['instruction'].split()[0] in ['push', 'pop'] for r in refs)
            counts.append(dict(function=name, bpf_register=bpf, x86_register=x86,
                raw_mentions=raw, ordinary_instruction_mentions=ordinary,
                descriptor_mentions=raw-ordinary, JIT_register_mentions=len(refs),
                JIT_save_restore_only=unused,
                descriptor_only_save=raw > 0 and ordinary == 0 and unused))
    for name, data in [('register-mentions', counts), ('descriptor-encodings', descriptors)]:
        if not data:
            continue
        with (args.out / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / (name + '.csv')).stat().st_size <= 1_000_000


if __name__ == '__main__':
    main()
