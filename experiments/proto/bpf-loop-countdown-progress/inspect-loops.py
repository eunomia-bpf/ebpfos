#!/usr/bin/env python3
"""Extract loop instructions from saved output; no program execution."""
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
    with tarfile.open(args.out / 'kvm/bpf-loop-countdown-progress.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for entry in entries:
            name = entry['entry']
            dump = gzip.decompress((args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode()
            instructions = {}
            for line in dump.splitlines():
                match = re.match(r'^\s*([0-9]+):\s+(?:[0-9a-f]{2}\s+)+\s*(\S.*)$', line)
                if match:
                    instructions[int(match[1])] = match[2]
            def selected(slots):
                return '; '.join(f'{slot}: {instructions[slot]}' for slot in slots)
            countdown = entry['progress_form'] == 'countdown'
            progress_slots = [18, 20, 23] if countdown else [17, 20]
            command_slots = [12, 14, 59] if countdown else [56, 58, 59]
            ir = gzip.decompress((args.out / (name + '-optimized-ir.gz')).read_bytes()).decode()
            ir_lines = [line.strip() for line in ir.splitlines()
                        if re.search(r' = (phi|icmp|add|and|trunc|zext|getelementptr)', line)]
            member = members['0.' + name + '.verifier']
            log = archive.extractfile(member).read().decode().splitlines()
            branch = next((line for line in log if re.match(
                r'^\d+: \([0-9a-f]+\) if (w8 < w7|r7 != 0x0)', line)), '')
            guard = next((line for line in log if line.startswith('9: (')), '')
            rows.append(dict(entry=name, progress_form=entry['progress_form'],
                             bound=entry['max_visits'], compiler_guard=selected([6, 7, 8, 9]),
                             compiler_progress=selected(progress_slots),
                             compiler_command_address=selected(command_slots),
                             optimized_ir_values='; '.join(ir_lines),
                             verifier_log_bytes=member.size, detailed_trace=int(bool(branch)),
                             first_verifier_guard=guard, first_verifier_loop_branch=branch))
    with (args.csv_dir / 'loop-code.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.out / 'loop-code.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'inspect-loops.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=row['entry'], detailed_trace=row['detailed_trace'],
                          log_bytes=row['verifier_log_bytes']) for row in rows]))


if __name__ == '__main__':
    main()
