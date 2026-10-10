#!/usr/bin/env python3
"""Extract actual count/guard states from saved logs; no program execution."""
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
spec = importlib.util.spec_from_file_location('count_width_saved_code', HERE / 'run.py')
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    rows, texts = [], {}
    with tarfile.open(args.out / 'kvm/bpf-loop-count-width.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for name in source.NAMES:
            shape = name.split('_')[0]
            bound = int(shape[1:])
            member = members['0.' + name + '.verifier']
            lines = archive.extractfile(member).read().decode().splitlines()
            dump = gzip.decompress((args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode()
            text, relocations = source.entry_text(dump)
            texts[name] = (text, relocations)
            def first(slot):
                return next((line for line in lines if line.startswith(f'{slot}: (')), '')
            masks = [line for line in lines if re.match(r'^\d+: \(57\) r7 &= 255', line)]
            branches = [line for line in lines if re.match(r'^\d+: \([0-9a-f]+\) if [rw]8 < [rw]7', line)]
            beyond = next((line for line in branches
                           if re.search(r'\bR8=(\d+)\b', line)
                           and int(re.search(r'\bR8=(\d+)\b', line)[1]) > bound), '')
            rows.append(dict(entry=name, count_bits=64 if shape.startswith('w') else 32,
                             max_visits=bound, elf_text_bytes=len(text), relocations=len(relocations),
                             verifier_log_bytes=member.size,
                             detailed_trace=int(bool(branches)),
                             masked_loop_count=masks[0] if masks else '',
                             guard_slot_8=first(8), guard_slot_9=first(9),
                             first_loop_branch=branches[0] if branches else '',
                             first_branch_beyond_source_bound=beyond,
                             abstract_counter=int(re.search(r'\bR8=(\d+)\b', beyond)[1]) if beyond else ''))
    with (args.csv_dir / 'count-ranges.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    differences = []
    for left, right in [('w32_guard_inline', 'w31_guard_inline'), ('w33_guard_inline', 'w32_guard_inline')]:
        a, ar = texts[left]
        b, br = texts[right]
        assert len(a) == len(b)
        offsets = [i for i in range(len(a)) if a[i] != b[i]]
        differences.append(dict(left_entry=left, right_entry=right, text_bytes=len(a),
                                equal_relocations=int(ar == br), changed_bytes=len(offsets),
                                byte_offsets=';'.join(map(str, offsets)),
                                left_values=';'.join(f'{a[i]:02x}' for i in offsets),
                                right_values=';'.join(f'{b[i]:02x}' for i in offsets)))
    with (args.csv_dir / 'wide-bytes.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(differences[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(differences)
    (args.out / 'count-ranges.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'wide-bytes.json.gz').write_bytes(gzip.compress(json.dumps(differences, indent=2).encode()))
    (args.out / 'inspect-counts.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=row['entry'], abstract_counter=row['abstract_counter'],
                           log_bytes=row['verifier_log_bytes']) for row in rows]))


if __name__ == '__main__':
    main()
