#!/usr/bin/env python3
"""Compare saved unlinked entries after KVM; this does not execute programs."""
import argparse
import csv
import gzip
import importlib.util
import json
import sys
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
    for mask in source.MASKS:
        dump = gzip.decompress((args.out / f'm{mask}_guard_inline-entry-disassembly.gz').read_bytes()).decode()
        texts[mask] = source.entry_text(dump)
    rows = []
    for right, left in zip(source.MASKS[:-1], source.MASKS[1:]):
        a, ar = texts[left]
        b, br = texts[right]
        assert len(a) == len(b)
        offsets = [i for i in range(len(a)) if a[i] != b[i]]
        rows.append(dict(left_max=left, right_max=right, text_bytes=len(a),
                         equal_relocations=int(ar == br), changed_bytes=len(offsets),
                         byte_offsets=';'.join(map(str, offsets)),
                         left_values=';'.join(f'{a[i]:02x}' for i in offsets),
                         right_values=';'.join(f'{b[i]:02x}' for i in offsets)))
    with (args.csv_dir / 'mask-bytes.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.out / 'mask-inspection.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'inspect-mask.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps(rows))


if __name__ == '__main__':
    main()
