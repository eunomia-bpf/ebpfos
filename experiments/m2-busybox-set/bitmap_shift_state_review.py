#!/usr/bin/env python3
"""Review numeric recorded bitmap-shift fixture states; no product generation."""
import argparse
import json
from pathlib import Path
from closure_evidence import cases

MASK64 = (1 << 64) - 1
MASK256 = (1 << 256) - 1


def words(value):
    return [(value >> (64 * i)) & MASK64 for i in range(4)]


def review(text):
    rows = cases(text)
    assert set(rows) == {(mode, seed) for mode in range(2) for seed in range(512)}
    for (mode, seed), observed in rows.items():
        shift, alias = seed & 255, seed >> 8
        guard = 0x9e3779b97f4a7c15 ^ seed
        source = []
        for index in range(4):
            pattern = ((guard + 0x2545f4914f6cdd1d * index) & MASK64) ^ (1 << (seed & 63))
            source.append(pattern if seed & 16 else MASK64 if seed & 8 else 0)
        source_number = sum(value << (64 * i) for i, value in enumerate(source))
        complemented = source_number ^ MASK256
        supplied = complemented if alias else source_number
        intermediate = (supplied << shift) & MASK256 if mode == 0 else supplied >> shift
        final = intermediate >> shift if mode == 0 else (intermediate << shift) & MASK256
        expected = [0, 0, *words(complemented), *words(intermediate), *words(final),
                    *source, *words(final),
                    *[0xdedadead00000000 + seed + i for i in range(4)],
                    *([guard] * 6), shift, alias]
        if list(observed) != expected:
            raise ValueError(f'fixture state differs for {(mode, seed)}')
    return {'paired_case_rows_reviewed': len(rows), 'expected_numeric_words_per_case': 34,
            'state_differences': 0, 'distinct_shift_values': 256,
            'separate_source_cases': 512, 'in_place_source_cases': 512,
            'scope': 'Private 256-bit arithmetic, complement/intermediate/final words, original source/spare and guards; no general sizes, authority or concurrency proof.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--bpf', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    native, bpf = args.native.read_text(), args.bpf.read_text()
    assert cases(native) == cases(bpf)
    result = review(native)
    assert review(bpf) == result
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
