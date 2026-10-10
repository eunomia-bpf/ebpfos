#!/usr/bin/env python3
"""Read saved compiler guards and verifier traces; no program execution."""
import argparse
import csv
import gzip
import importlib.util
import json
import re
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('guard_saved_code', HERE / 'run.py')
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    rows = []
    with tarfile.open(args.out / 'kvm/bpf-loop-wide-guard-form.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for name in source.NAMES:
            shape = name.split('_')[0]
            member = members['0.' + name + '.verifier']
            log = archive.extractfile(member).read().decode().splitlines()
            dump = gzip.decompress((args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode()
            def compiler_slot(slot):
                return next(line.strip() for line in dump.splitlines()
                            if re.match(r'^\s*' + str(slot) + r':\s', line))
            def verifier_slot(slot):
                return next((line for line in log if line.startswith(f'{slot}: (')), '')
            branch = next((line for line in log
                           if re.match(r'^\d+: \([0-9a-f]+\) if [rw]8 < [rw]7', line)), '')
            rows.append(dict(entry=name, guard_form='decrement' if shape.startswith('d') else 'separate',
                             bound=int(shape[1:]), verifier_log_bytes=member.size,
                             compiler_mask_slot_6=compiler_slot(6), compiler_copy_slot_7=compiler_slot(7),
                             compiler_guard_slot_8=compiler_slot(8), compiler_guard_slot_9=compiler_slot(9),
                             detailed_trace=int(bool(branch)), verifier_guard_slot_9=verifier_slot(9),
                             first_loop_branch=branch))
    with (args.csv_dir / 'guard-code.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.out / 'guard-code.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'inspect-guards.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=row['entry'], detailed_trace=row['detailed_trace'],
                           log_bytes=row['verifier_log_bytes']) for row in rows]))


if __name__ == '__main__':
    main()
