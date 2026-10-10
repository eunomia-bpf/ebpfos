#!/usr/bin/env python3
"""Read the measured optimized IR and emitted code; no compilation or load."""
import argparse
import gzip
import json
import re
from pathlib import Path


def code_bytes(text):
    return b''.join(bytes.fromhex(chunk) for chunk in
                    re.findall(r'^\s*\d+:\s+((?:[0-9a-f]{2} ?)+)\s+', text, re.M))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out.resolve()
    rows = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))['cases']
    calls, callers = [], {}
    for row in rows:
        case = row['case']
        ir = gzip.decompress((out / (case + '-optimized-ir.gz')).read_bytes()).decode()
        disassembly = gzip.decompress((out / (case + '-disassembly.gz')).read_bytes()).decode()
        callers[case] = code_bytes(disassembly.split('Disassembly of section raw_tp/sys_enter:', 1)[1])
        calls.append(dict(case=case, source_call_sites=1 if row['common'] else row['paths'],
                          optimized_ir_calls=len(re.findall(r'call.*@recurrence\(', ir)),
                          emitted_calls=row['observed_calls']))
    pairs = []
    for paths in sorted({row['paths'] for row in rows}):
        for linkage in ['static', 'global']:
            a, b = (f'{linkage}_{placement}_{paths}' for placement in ['separate', 'common'])
            pairs.append(dict(paths=paths, linkage=linkage,
                              caller_bytes_equal_before_relocation=callers[a] == callers[b]))
    summary = dict(calls=calls, placement_pairs=pairs)
    with gzip.open(out / 'shape-analysis.json.gz', 'wt') as stream:
        json.dump(summary, stream, indent=2)
    with gzip.open(out / 'analyze.py.gz', 'wb') as stream:
        stream.write(Path(__file__).read_bytes())
    print(json.dumps(summary, indent=2))
if __name__ == '__main__': main()
