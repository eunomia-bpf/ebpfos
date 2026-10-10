#!/usr/bin/env python3
"""Compare retained native entry text and relocations before linking."""
import argparse
import csv
import gzip
import re
from pathlib import Path


def entry(raw):
    instructions, relocations = {}, []
    for line in gzip.decompress(raw.read_bytes()).decode().splitlines():
        match = re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)', line)
        if match:
            start = int(match[1], 16)
            for offset, byte in enumerate(bytes.fromhex(match[2])):
                assert start + offset not in instructions
                instructions[start + offset] = byte
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match: relocations.append((int(match[1], 16), match[2], match[3]))
    assert sorted(instructions) == list(range(len(instructions)))
    return bytes(instructions[i] for i in range(len(instructions))), relocations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    (args.out / 'compare.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), compresslevel=6))
    rows = []
    for style in ['inline', 'shared']:
        plain, pr = entry(args.out / ('plain_' + style + '-entry-disassembly.gz'))
        hint, hr = entry(args.out / ('hint_' + style + '-entry-disassembly.gz'))
        rows.append(dict(style=style, plain_text_bytes=len(plain), hint_text_bytes=len(hint),
                         equal_unlinked_text=int(plain == hint), plain_relocations=len(pr),
                         hint_relocations=len(hr), equal_relocations=int(pr == hr)))
    with (args.csv_dir / 'code.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    assert sum(p.stat().st_size for p in args.csv_dir.glob('*.csv')) <= 1_000_000
    print(rows)


if __name__ == '__main__': main()
