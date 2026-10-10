#!/usr/bin/env python3
"""Read saved command addressing and paired instruction differences."""
import argparse
import csv
import gzip
import json
import re
import tarfile
from pathlib import Path


def parse(dump):
    instructions, relocations = {}, []
    for line in dump.splitlines():
        match = re.match(r'^\s*([0-9]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$', line)
        if match:
            instructions[int(match[1])] = (bytes.fromhex(match[2]), match[3])
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match:
            relocations.append((int(match[1], 16), match[2], match[3]))
    return instructions, relocations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    with (args.csv_dir / 'admission.csv').open() as stream:
        entries = list(csv.DictReader(stream))
    rows = []
    with tarfile.open(args.out / 'kvm/bpf-loop-derived-command-index.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for entry in entries:
            name = entry['entry']
            control = 'c' + name[1:]
            def compiled(entry_name):
                dump = gzip.decompress((args.out / (entry_name + '-entry-disassembly.gz')).read_bytes()).decode()
                return parse(dump)
            instructions, relocations = compiled(name)
            reference, control_relocations = compiled(control)
            text = b''.join(value[0] for value in instructions.values())
            control_text = b''.join(value[0] for value in reference.values())
            def selected(slots):
                return '; '.join(f'{slot}: {instructions[slot][1]}' for slot in slots)
            differences = sorted(slot for slot in set(instructions) | set(reference)
                                 if instructions.get(slot) != reference.get(slot))
            ir = gzip.decompress((args.out / (name + '-optimized-ir.gz')).read_bytes()).decode()
            ir_lines = [line.strip() for line in ir.splitlines()
                        if re.search(r' = (phi|icmp|add|and|sub|trunc|zext|getelementptr)', line)]
            member = members['0.' + name + '.verifier']
            log = archive.extractfile(member).read().decode().splitlines()
            branch = next((line for line in log if re.match(
                r'^\d+: \([0-9a-f]+\) if r7 != 0x0', line)), '')
            rows.append(dict(entry=name, command_index_form=entry['command_index_form'],
                             bound=entry['max_visits'], control=control,
                             unequal_instruction_slots=';'.join(map(str, differences)),
                             unequal_byte_offsets=';'.join(str(i) for i in range(max(len(text), len(control_text)))
                                                          if text[i:i+1] != control_text[i:i+1]),
                             equal_relocations=int(relocations == control_relocations),
                             compiler_guard=selected([6, 7, 8, 9]),
                             compiler_progress=selected([18, 20, 23]),
                             compiler_command_address=selected([12, 14, 59]),
                             compiler_independent_writes=selected([10, 11, 21, 22]),
                             optimized_ir_values='; '.join(ir_lines),
                             verifier_log_bytes=member.size, detailed_trace=int(bool(branch)),
                             first_verifier_guard=next((line for line in log if line.startswith('9: (')), ''),
                             first_verifier_loop_branch=branch))
    with (args.csv_dir / 'index-code.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.out / 'index-code.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'inspect-code.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=row['entry'], differences=row['unequal_instruction_slots'],
                          byte_offsets=row['unequal_byte_offsets'], log_bytes=row['verifier_log_bytes'])
                         for row in rows]))


if __name__ == '__main__':
    main()
