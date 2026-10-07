#!/usr/bin/env python3
"""Review recorded numeric bitmap conversion states; report-only oracle."""
import argparse
import json
from pathlib import Path
from closure_evidence import cases

MASK64 = (1 << 64) - 1


def wide_words(number):
    return [(number >> (64 * i)) & MASK64 for i in range(4)]


def replace_prefix(destination, source, bits, granularity):
    # A conversion overwrites complete destination elements, zeroing only
    # the unused bits of the final copied element; untouched elements survive.
    extent = ((bits + granularity - 1) // granularity) * granularity
    return ((destination >> extent) << extent) | (source & ((1 << bits) - 1))


def review(text):
    rows = cases(text)
    assert set(rows) == {(mode, seed) for mode in range(2) for seed in range(512)}
    for (mode, seed), observed in rows.items():
        bits = 256 if seed == 511 else seed & 255
        guard = 0x9e3779b97f4a7c15 ^ seed
        source = [MASK64 ^ (((guard + 0x2545f4914f6cdd1d * i) & MASK64)
                            ^ (1 << (seed & 63))) for i in range(4)]
        source_number = sum(word << (64 * i) for i, word in enumerate(source))
        wide_initial = sum((0xdedadead00000000 + seed + i) << (64 * i) for i in range(4))
        narrow_initial = sum((0xa5f00000 + seed + i) << (32 * i) for i in range(8))
        if mode == 0:
            narrow = replace_prefix(narrow_initial, source_number, bits, 32)
            intermediate = narrow
            wide = replace_prefix(wide_initial, narrow, bits, 64)
            final = wide
        else:
            wide = replace_prefix(wide_initial, source_number, bits, 64)
            intermediate = wide
            narrow = replace_prefix(narrow_initial, wide, bits, 32)
            final = narrow
        expected = [0, 0, *wide_words(intermediate), *wide_words(final),
                    guard, *source, guard, guard, *wide_words(wide), guard,
                    guard, *source, guard, guard, *wide_words(narrow), guard]
        if list(observed) != expected:
            raise ValueError(f'fixture state differs for {(mode, seed)}')
    return {'paired_case_rows_reviewed': len(rows), 'expected_numeric_words_per_case': 34,
            'state_differences': 0, 'distinct_bit_lengths': 257,
            'conversion_orders': 2, 'final_buffer_and_guard_bytes_per_case': 192,
            'scope': 'Private distinct 256-bit buffers: integer prefix/tail semantics, unchanged elements, source buffers, intermediate/final words and all guards; no arbitrary caller, alias or shared authority proof.'}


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
