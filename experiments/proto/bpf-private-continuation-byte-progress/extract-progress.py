#!/usr/bin/env python3
"""Extract the first logged packing and unpacking path, not a runtime trace."""
import argparse
import csv
import gzip
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--csv-dir', type=Path, required=True)
args = parser.parse_args()
rows = []
for quantum in [1, 4, 16, 40]:
    for form in ['wide', 'byte']:
        shape = form + str(quantum)
        lines = gzip.decompress((args.out / (shape + '-verifier.gz')).read_bytes()).decode().splitlines()
        markers = [
            ('pack', 'return (index << 8) | cursor' if form == 'byte' else 'return ((unsigned long)index << 32) | cursor', 12),
            ('unpack', 'index = (progress >> 8) & 255' if form == 'byte' else 'index = (unsigned)(progress >> 32)', 24),
        ]
        for phase, text, length in markers:
            positions = [i for i, line in enumerate(lines) if text in line]
            if not positions:
                continue  # Successful level-one logs retain no detailed paths.
            start = positions[0]
            for i in range(start, min(start + length, len(lines))):
                rows.append(dict(entry=shape, phase=phase, line_number=i+1, text=lines[i]))
with (args.csv_dir / 'progress-trace.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=['entry', 'phase', 'line_number', 'text'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
print('extracted', len(rows), 'verifier lines')
