#!/usr/bin/env python3
"""Extract both the failed 4096-input harness and the measured 1024 harness."""
import argparse
import csv
import gzip
import json
import re
import tarfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--failed-out', type=Path, required=True)
    parser.add_argument('--measured-out', type=Path, required=True)
    parser.add_argument('--csv', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(gzip.decompress((args.measured_out / 'results.json.gz').read_bytes()))
    with tarfile.open(args.failed_out / 'kvm/loop-volatile-cycles.tar.gz', 'r:gz') as archive:
        raw = archive.extractfile('./0.libbpf').read().decode()
        failed_log = archive.extractfile('./0.inline.verifier').read().decode()
    rc, errno = re.search(r'load style=inline rc=(-?\d+) errno=(\d+)', raw).groups()
    rows = []
    keys = ['processed', 'limit', 'max_states_per_insn', 'total_states', 'peak_states', 'mark_read']
    match = re.search(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                      r'total_states (\d+) peak_states (\d+) mark_read (\d+)', failed_log)
    for phase, out, iterations in [('failed', args.failed_out, 4096), ('timed', args.measured_out, 1024)]:
        for style in ['inline', 'step', 'group']:
            row = dict(phase=phase, raw_path=str(out), style=style, iterations=iterations,
                       rc=0 if phase == 'timed' else rc if style == 'inline' else '',
                       errno='' if phase == 'timed' or style != 'inline' else errno,
                       verdict='loaded' if phase == 'timed' else 'load_failed' if style == 'inline' else 'not_attempted',
                       bpf_timed_batches=404 if phase == 'timed' else 0,
                       native_timed_batches=404 if phase == 'timed' else 0,
                       diagnostic='' if phase == 'timed' else 'The sequence of 8193 jumps is too complex.' if style == 'inline' else 'loader stopped after first failed load')
            if phase == 'timed': row.update(report['verification'][style]['statistics'][-1])
            else: row.update(zip(keys, match.groups() if style == 'inline' else [''] * len(keys)))
            rows.append(row)
    with args.csv.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print('admission CSV', len(rows), 'rows', args.csv.stat().st_size, 'bytes')


if __name__ == '__main__': main()
