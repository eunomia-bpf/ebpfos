#!/usr/bin/env python3
"""Independent bit-pattern review of the private source counter pilot."""
import argparse
import json
from pathlib import Path

MASK = (1 << 32) - 1
SATURATED = 0xc0000000
BASES = (0, 1, 2, 3, 0x3fffffff, 0x40000000, 0x7ffffffe, 0x7fffffff,
         0x80000000, 0x80000001, 0xbfffffff, 0xc0000000,
         0xc0000001, 0xdfffffff, 0xfffffffe, 0xffffffff)


def increment(old):
    new = (old + 1) & MASK
    return SATURATED if old == 0 or (old | new) & 0x80000000 else new


def expected(selection, seed):
    initial = (BASES[seed & 15] + ((seed >> 4) & 31)) & MASK
    if selection == 0:
        intermediate = increment(initial)
        result = int(intermediate == 1)
        final = 0 if result else intermediate
    else:
        result = int(initial == 1)
        intermediate = 0 if result else initial
        final = increment(intermediate)
    return [result, 0, final, intermediate, initial, 0x123456789abcdef0 ^ seed]


def review(path):
    observed = {}
    for line in path.read_text().splitlines():
        if not line.startswith('CASE '):
            continue
        values = list(map(int, line.split()[1:]))
        assert len(values) == 8, (path, line)
        selection, seed = values[:2]
        assert selection in (0, 1) and 0 <= seed < 512
        assert (selection, seed) not in observed
        assert values[2:] == expected(selection, seed), (path, values)
        observed[selection, seed] = values[2:]
    assert len(observed) == 1024, (path, len(observed))
    return {
        'cases': len(observed),
        'distinct_initial_counts': len({values[4] for values in observed.values()}),
        'successful_decrements': sum(values[0] for values in observed.values()),
        'saturated_final_counts': sum(values[2] == SATURATED for values in observed.values()),
        'matched_values': len(observed) * 6,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', type=Path, nargs='+')
    args = parser.parse_args()
    print(json.dumps({str(path): review(path) for path in args.logs}, indent=2))


if __name__ == '__main__':
    main()
