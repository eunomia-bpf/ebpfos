#!/usr/bin/env python3
"""Read saved compiler output and stock logs without another guest run."""
import argparse
import csv
import gzip
import json
import re
import tarfile
from pathlib import Path


def compiled(text):
    instructions, encoded, relocations = {}, {}, []
    for line in text.splitlines():
        match = re.match(r'^\s*([0-9]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$', line)
        if match:
            slot = int(match[1])
            instructions[slot] = re.sub(r' <[^>]+>$', '', match[3])
            encoded[slot] = bytes.fromhex(match[2])
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match:
            relocations.append((int(match[1], 16), match[2], match[3]))
    return instructions, b''.join(encoded[slot] for slot in sorted(encoded)), relocations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    entries = list(csv.DictReader((args.csv_dir / 'admission.csv').open()))
    rows = []
    with tarfile.open(args.out / 'kvm/bpf-loop-paired-unmasked-ordinal.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for entry in entries:
            name = entry['entry']
            instructions, text, relocations = compiled(gzip.decompress(
                (args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode())
            reference = name[0] + '32_guard_inline'
            _, reference_text, reference_relocations = compiled(gzip.decompress(
                (args.out / (reference + '-entry-disassembly.gz')).read_bytes()).decode())
            pointer = entry['command_addressing'] == 'pointer'
            def selected(slots):
                return '; '.join(f'{slot}: {instructions[slot]}' for slot in slots)
            ir = gzip.decompress((args.out / (name + '-optimized-ir.gz')).read_bytes()).decode()
            ir_lines = [line.strip() for line in ir.splitlines()
                        if re.search(r' = (phi|icmp|add|and|lshr|sub|trunc|zext|getelementptr)', line)]
            member = members['0.' + name + '.verifier']
            log = archive.extractfile(member).read().decode().splitlines()
            branch = next((line for line in log if re.match(
                r'^\d+: \([0-9a-f]+\) if r8 != 0x0', line)), '')
            stack = [(slot, op) for slot, op in instructions.items() if 'r10' in op]
            rows.append(dict(entry=name, command_addressing=entry['command_addressing'],
                             bound=entry['max_visits'], group_pointer_bias_bytes=0 if pointer else 1, same_form_reference=reference,
                             text_bytes=len(text), unequal_byte_offsets=';'.join(
                                 str(i) for i in range(max(len(text), len(reference_text)))
                                 if text[i:i+1] != reference_text[i:i+1]),
                             equal_relocations=int(relocations == reference_relocations),
                             compiler_guard=selected([7, 8, 9, 10, 54 if pointer else 52]),
                             compiler_command_initialization=selected([12, 14, 46, 53] if pointer else [13, 51, 53, 55, 57]),
                             compiler_progress=selected([55, 62, 65, 67] if pointer else [56, 64, 67, 69]),
                             compiler_command_reads=selected([48, 107, 145] if pointer else [46, 109, 147]),
                             compiler_command_addresses=selected([107, 145] if pointer else [109, 147]),
                             compiler_stack_accesses='; '.join(f'{slot}: {op}' for slot, op in stack),
                             stack_loads=sum(op.startswith('r') for slot, op in stack),
                             stack_stores=sum(op.startswith('*') for slot, op in stack),
                             optimized_ir_values='; '.join(ir_lines),
                             verifier_log_bytes=member.size, detailed_trace=int(bool(branch)),
                             first_verifier_guard=next((line for line in log if line.startswith('10: (')), ''),
                             first_verifier_loop_branch=branch))
    with (args.csv_dir / 'loop-code.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.out / 'loop-code.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'inspect-loops.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=row['entry'], detailed_trace=row['detailed_trace'],
                          log_bytes=row['verifier_log_bytes'], stack_loads=row['stack_loads'],
                          stack_stores=row['stack_stores'], unequal_byte_offsets=row['unequal_byte_offsets'])
                         for row in rows]))


if __name__ == '__main__':
    main()
