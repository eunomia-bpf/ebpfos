#!/usr/bin/env python3
"""Review recorded byte-reader states; report-only, never a code producer."""
import argparse
import json
from pathlib import Path
from closure_evidence import cases

MASK64 = (1 << 64) - 1


def review(text):
    rows = cases(text)
    assert set(rows) == {(mode, seed) for mode in range(2) for seed in range(512)}
    for (mode, seed), observed in rows.items():
        assert len(observed) == 50 and observed[:2] == (0, 0)
        values = observed[2:]
        guard = 0xfedcba9876543210 ^ seed
        assert all(values[i] == guard for i in [12, 21, 22, 31, 32, 41, 42, 44])
        state = [(seed * 0x9e3779b9 + i * 0x1020304) & 0xffffffff for i in range(16)]
        state[12] = (state[12] + 1) & 0xffffffff
        assert list(values[13:21]) == [state[2*i] | (state[2*i+1] << 32) for i in range(8)]
        # The source is produced through the original ChaCha export in both
        # separately run guests. This review checks the consumer, not ChaCha.
        source = b''.join(word.to_bytes(8, 'little') for word in values[23:31])
        output = bytearray([0xa5] * 64)
        position = [0, 1, 31, 63, 64, 65, -1, (1 << 63) - 1][seed >> 6]
        available = 64 if mode == 0 else (32 if seed & 32 else 0)
        count = (64 if seed & 63 == 63 else seed & 63) if mode == 0 else (seed & 31) * 4
        assert values[45:] == (available, count, seed)
        for call, (offset, requested) in enumerate([(0, count), (32, seed & 15)]):
            if position < 0:
                returned = -22
            elif position >= available:
                returned = 0
            else:
                returned = min(requested, available - position)
                output[offset:offset+returned] = source[position:position+returned]
                position += returned
            assert values[2*call] == returned & MASK64
            assert values[2*call+1] == position & MASK64
            begin = 4 if call == 0 else 33
            assert b''.join(word.to_bytes(8, 'little') for word in values[begin:begin+8]) == output
        assert values[43] == position & MASK64
    return {'paired_case_rows_reviewed': len(rows), 'numeric_words_per_case': 50,
            'state_differences': 0, 'observed_final_state_and_guard_bytes': 264,
            'scope': 'Private distinct buffers and cursor: both returns/cursors, intermediate and final output bytes, all guards and post-export source state. Uses the original ChaCha-export bytes; not a separate ChaCha proof, arbitrary extent or shared ownership proof.'}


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
