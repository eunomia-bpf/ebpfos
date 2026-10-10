#!/usr/bin/env python3
"""Compare saved unlinked entries after KVM; this does not execute programs."""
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
spec = importlib.util.spec_from_file_location('range_saved_code', HERE / 'run.py')
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    texts = {}
    for bound in source.BOUNDS:
        dump = gzip.decompress((args.out / f'b{bound}_guard_inline-entry-disassembly.gz').read_bytes()).decode()
        texts[bound] = source.entry_text(dump)
    rows = []
    for right, left in zip(source.BOUNDS[:-1], source.BOUNDS[1:]):
        a, ar = texts[left]
        b, br = texts[right]
        assert len(a) == len(b)
        offsets = [i for i in range(len(a)) if a[i] != b[i]]
        rows.append(dict(left_max=left, right_max=right, text_bytes=len(a),
                         equal_relocations=int(ar == br), changed_bytes=len(offsets),
                         byte_offsets=';'.join(map(str, offsets)),
                         left_values=';'.join(f'{a[i]:02x}' for i in offsets),
                         right_values=';'.join(f'{b[i]:02x}' for i in offsets)))
    with (args.csv_dir / 'bound-bytes.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.out / 'bound-inspection.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    ranges = []
    with tarfile.open(args.out / 'kvm/bpf-loop-contiguous-count-bound.tar.gz', 'r:gz') as archive:
        for bound in source.BOUNDS:
            suffix = f'.b{bound}_guard_inline.verifier'
            member = next(m for m in archive if m.name.endswith(suffix))
            lines = archive.extractfile(member).read().decode().splitlines()
            def first(slot):
                return next(line for line in lines if line.startswith(f'{slot}: ('))
            branches = [line for line in lines if line.startswith('21: (ad) if r8 < r7')]
            beyond = next(line for line in branches
                          if re.search(r'\bR8=(\d+)\b', line)
                          and int(re.search(r'\bR8=(\d+)\b', line)[1]) > bound)
            ranges.append(dict(entry=f'b{bound}_guard_inline', source_bound=bound,
                               verifier_log_bytes=member.size,
                               guard_slot_8=first(8), guard_slot_9=first(9),
                               masked_loop_count_slot_12=first(12),
                               first_loop_branch=branches[0],
                               first_branch_beyond_source_bound=beyond,
                               abstract_counter=int(re.search(r'\bR8=(\d+)\b', beyond)[1])))
    with (args.csv_dir / 'guard-ranges.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ranges[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(ranges)
    (args.out / 'guard-ranges.json.gz').write_bytes(gzip.compress(json.dumps(ranges, indent=2).encode()))
    (args.out / 'inspect-bound.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps(dict(byte_differences=rows, source_bounds=source.BOUNDS,
                          first_abstract_counters_beyond_bound=[row['abstract_counter'] for row in ranges])))


if __name__ == '__main__':
    main()
