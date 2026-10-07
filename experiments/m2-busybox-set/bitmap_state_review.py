"""Review bounded bitmap fixture observations; no source/IR generation."""
import argparse
from collections import Counter
import json
from pathlib import Path

from closure_evidence import cases

WORD = (1 << 64) - 1


def expected_state(order, seed):
    mode = (seed >> 5) & 3
    bits = ((seed & 3) + 1) * 64 if seed & 256 else seed & 255
    guard = 0x9e3779b97f4a7c15 ^ seed
    pattern = [((guard + 0x2545f4914f6cdd1d * i) & WORD) ^ (1 << (seed & 63))
               for i in range(4)]
    left = pattern.copy() if seed & 16 else [0] * 4
    right = [(~v & WORD) if seed & 8 else v for v in pattern]
    output = [0xdedadead00000000 + seed + i for i in range(4)]
    dest = left if mode in (1, 3) else right if mode == 2 else output
    second = left if mode == 3 else right
    observed = []
    and_result = False
    operations = ('and', 'or', 'xor') if order == 0 else ('xor', 'or', 'and')
    for operation in operations:
        nonzero = False
        for i in range((bits + 63) // 64):
            # Exact aliasing refers to these same lists across successive calls.
            a, b = left[i], second[i]
            value = a & b if operation == 'and' else a | b if operation == 'or' else a ^ b
            if operation == 'and' and bits % 64 and i == bits // 64:
                value &= (1 << (bits % 64)) - 1
            dest[i] = value
            nonzero |= value != 0
        if operation == 'and':
            and_result = nonzero
        observed.extend(dest)
    observed.extend(left + right + output + [guard] * 6 + [bits, mode])
    return (int(and_result), 0, *observed)


def review(native_log, bpf_log):
    native, bpf = cases(native_log), cases(bpf_log)
    if set(native) != {(order, seed) for order in range(2) for seed in range(512)}:
        raise ValueError('missing fixture input/order')
    if native != bpf:
        raise ValueError('different paired bitmap observations')
    for (order, seed), state in native.items():
        if state != expected_state(order, seed):
            raise ValueError(f'bitmap order {order}, seed {seed}: fixture state differs')
    bit_counts = Counter(state[-2] for state in native.values())
    return {'paired_cases': len(native), 'differences': 0,
            'source_functions_per_case': 3, 'call_orders': 2,
            'observed_words_per_case': 32, 'fixture_expectations_match': True,
            'alias_mode_cases': dict(Counter(state[-1] for state in native.values())),
            'and_return_cases': dict(Counter(state[0] for state in native.values())),
            'distinct_bit_counts': len(bit_counts), 'zero_bit_cases': bit_counts[0],
            'maximum_bit_cases': bit_counts[256],
            'partial_tail_cases': sum(count for bits, count in bit_counts.items() if bits % 64),
            'scope': 'Bounded private-buffer source outputs, snapshots, operands '
                     'and guards; no general-size, shared locking, publication or switching proof.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--bpf', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = review(args.native.read_text(), args.bpf.read_text())
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
