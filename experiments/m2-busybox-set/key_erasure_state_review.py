#!/usr/bin/env python3
"""Review recorded private key-erasure states; no source/code generation."""
from collections import Counter


def chacha20(key):
    """Bounded integer test oracle, with zero counter and nonce."""
    initial = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574]
    initial += [int.from_bytes(key[i:i+4], 'little') for i in range(0, 32, 4)]
    initial += [0, 0, 0, 0]
    state = initial.copy()

    def rotate(value, shift):
        return ((value << shift) | (value >> (32-shift))) & 0xffffffff

    def quarter(a, b, c, d):
        state[a] = (state[a]+state[b]) & 0xffffffff
        state[d] = rotate(state[d] ^ state[a], 16)
        state[c] = (state[c]+state[d]) & 0xffffffff
        state[b] = rotate(state[b] ^ state[c], 12)
        state[a] = (state[a]+state[b]) & 0xffffffff
        state[d] = rotate(state[d] ^ state[a], 8)
        state[c] = (state[c]+state[d]) & 0xffffffff
        state[b] = rotate(state[b] ^ state[c], 7)

    for _ in range(10):
        for indices in ((0,4,8,12), (1,5,9,13), (2,6,10,14), (3,7,11,15),
                        (0,5,10,15), (1,6,11,12), (2,7,8,13), (3,4,9,14)):
            quarter(*indices)
    block = b''.join(((a+b) & 0xffffffff).to_bytes(4, 'little')
                     for a, b in zip(state, initial))
    initial[12] = 1
    return block, b''.join(value.to_bytes(4, 'little') for value in initial)


def expected_words(function, seed):
    key = bytes((seed*13+i*29) & 255 for i in range(32))
    original_key = key
    output = bytes((seed*7+i*31) & 255 for i in range(32))
    states, keys, outputs = [], [], []
    length = seed % 33
    for count in (length, 32-length):
        block, state = chacha20(key)
        key = block[:32]
        keys.append(key)
        if function:
            state = state[:16]+block[32:32+count]+state[16+count:]
        else:
            output = block[32:32+count]+output[count:]
        states.append(state)
        outputs.append(output)
    tail = bytes((seed*13+i*29) & 255 for i in range(32, 48))
    packed = states[0]+states[1]+original_key+keys[0]+keys[1]+outputs[0]+outputs[1]+tail
    guard = 0xfedcba9876543210 ^ seed
    return [int.from_bytes(packed[i:i+8], 'little') for i in range(0, len(packed), 8)]+[guard, guard]


def review(native_log, bpf_log):
    arms = [[line.split() for line in log.splitlines() if line.startswith('CASE ')]
            for log in (native_log, bpf_log)]
    if arms[0] != arms[1]:
        raise ValueError('native/BPF key-erasure reports differ')
    seen, lengths, keys = set(), Counter(), set()
    for row in arms[0]:
        if len(row) != 45:
            raise ValueError('incomplete key/state/output/tail/guard report')
        _, function, seed, result, untouched, *values = row
        function, seed = int(function), int(seed)
        if function not in (0, 1) or not 0 <= seed < 512 or (function, seed) in seen:
            raise ValueError('duplicate or unexpected private fixture input')
        if result != '0' or untouched != '0':
            raise ValueError('fixture return/untouched check failed')
        if list(map(int, values)) != expected_words(function, seed):
            raise ValueError(f'independent state mismatch at {function}/{seed}')
        seen.add((function, seed))
        lengths.update((seed % 33, 32-seed % 33))
        keys.add(bytes((seed*13+i*29) & 255 for i in range(32)))
    if seen != {(function, seed) for function in range(2) for seed in range(512)}:
        raise ValueError('missing alias/separate input bank')
    return {'paired_cases': len(seen), 'differences': 0,
            'independently_checked_words': len(seen)*40,
            'aliased_cases': 512, 'separate_cases': 512,
            'distinct_initial_keys': len(keys), 'source_calls': 2048,
            'copy_lengths': dict(sorted(lengths.items())),
            'scope': 'Two sequential source calls per private global/state/output instance, '
                     'all 40 reported words checked, including alias output; '
                     'RNG locking, entropy, shared ownership and concurrency unproved.'}
