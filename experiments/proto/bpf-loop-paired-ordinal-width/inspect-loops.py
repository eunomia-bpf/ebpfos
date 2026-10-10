#!/usr/bin/env python3
"""Extract saved loop progress, command reads and stack traffic."""
import argparse
import csv
import gzip
import json
import re
import tarfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    with (args.csv_dir / 'admission.csv').open() as stream:
        entries = list(csv.DictReader(stream))
    rows = []
    with tarfile.open(args.out / 'kvm/bpf-loop-paired-ordinal-width.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for entry in entries:
            name = entry['entry']
            dump = gzip.decompress((args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode()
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
            instructions, text, relocations = compiled(dump)
            reference = name[0] + '32_guard_inline'
            reference_dump = gzip.decompress((args.out / (reference + '-entry-disassembly.gz')).read_bytes()).decode()
            _, reference_text, reference_relocations = compiled(reference_dump)
            assert entry['odd_placement'] == 'first'
            first = True
            pair_reference = 'n' + name[1:]
            pair_dump = gzip.decompress((args.out / (pair_reference + '-entry-disassembly.gz')).read_bytes()).decode()
            pair_ops, pair_text, pair_relocations = compiled(pair_dump)
            def selected(slots):
                return '; '.join(f'{slot}: {instructions[slot]}' for slot in slots)
            command_slots = [46, 110, 154] if first else [74, 116, 160]
            progress_slots = [53, 60, 63, 65] if first else [18, 26, 28, 30]
            guard_slots = [7, 8, 9, 10, 12, 14, 52] if first else [7, 8, 10, 15, 123, 124, 126]
            ir = gzip.decompress((args.out / (name + '-optimized-ir.gz')).read_bytes()).decode()
            ir_lines = [line.strip() for line in ir.splitlines()
                        if re.search(r' = (phi|icmp|add|and|lshr|sub|trunc|zext|getelementptr)', line)]
            member = members['0.' + name + '.verifier']
            log = archive.extractfile(member).read().decode().splitlines()
            counter = '8' if first else '3'
            branch = next((line for line in log if re.match(
                r'^\d+: \([0-9a-f]+\) if r' + counter + ' != 0x0', line)), '')
            guard_slot = 10 if first else 8
            stack = [(slot, op) for slot, op in instructions.items() if 'r10' in op]
            rows.append(dict(entry=name, command_ordinal_bits=entry['command_ordinal_bits'],
                             narrow_reference=pair_reference,
                             unequal_narrow_byte_offsets=';'.join(str(i) for i in range(max(len(text),len(pair_text))) if text[i:i+1]!=pair_text[i:i+1]),
                             equal_narrow_relocations=int(relocations==pair_relocations),
                             differing_narrow_operations='; '.join(f'{slot}: {pair_ops.get(slot)} -> {op}' for slot,op in instructions.items() if pair_ops.get(slot)!=op),
                             visit_group_width=entry['visit_group_width'], odd_placement=entry['odd_placement'],
                             bound=entry['max_visits'], same_form_reference=reference,
                             text_bytes=len(text), unequal_byte_offsets=';'.join(
                                 str(i) for i in range(max(len(text), len(reference_text)))
                                 if text[i:i+1] != reference_text[i:i+1]),
                             equal_relocations=int(relocations == reference_relocations),
                             compiler_guard=selected(guard_slots),
                             compiler_progress=selected([13, 48, 49, 50, 51, *progress_slots]),
                             compiler_command_reads=selected(command_slots),
                             compiler_command_indices=selected([105, 106, 148, 149, 150])
                                 if first else selected([70, 112]),
                             compiler_stack_accesses='; '.join(f'{slot}: {op}' for slot, op in stack),
                             stack_loads=sum(op.startswith('r') for slot, op in stack),
                             stack_stores=sum(op.startswith('*') for slot, op in stack),
                             optimized_ir_values='; '.join(ir_lines),
                             verifier_log_bytes=member.size, detailed_trace=int(bool(branch)),
                             first_verifier_guard=next((line for line in log if line.startswith(f'{guard_slot}: (')), ''),
                             first_verifier_loop_branch=branch))
    with (args.csv_dir / 'loop-code.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.out / 'loop-code.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'inspect-loops.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=row['entry'], detailed_trace=row['detailed_trace'],
                          log_bytes=row['verifier_log_bytes'], stack_loads=row['stack_loads'],
                          stack_stores=row['stack_stores'],
                          reference=row['same_form_reference'], unequal_byte_offsets=row['unequal_byte_offsets'])
                         for row in rows]))


if __name__ == '__main__':
    main()
