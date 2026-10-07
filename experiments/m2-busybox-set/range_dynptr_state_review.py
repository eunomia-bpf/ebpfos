"""Review recorded bounded fixture outputs; no source or IR generation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from closure_evidence import cases

WORD = (1 << 64) - 1


def bitmap_ranges(native_log, bpf_log):
    native, bpf = cases(native_log), cases(bpf_log)
    if set(native) != {(group, seed) for group in range(2) for seed in range(512)} or native != bpf:
        raise ValueError('incomplete/different bitmap range pairs')
    lengths, starts, crossings, ends = set(), set(), 0, Counter()
    for (group, seed), row in native.items():
        start, length = seed & 127, 129 if seed & 256 else (seed >> 1) & 63
        guard = 0x9e3779b97f4a7c15 ^ seed
        initial = [(((guard + 0x2545f4914f6cdd1d * i) & WORD) ^ (1 << (seed & 63)))
                   if seed & 16 else WORD if seed & 8 else 0 for i in range(4)]
        state = sum(word << (64 * i) for i, word in enumerate(initial))
        mask = ((1 << length) - 1) << start
        snapshots = []
        for operation in (('set', 'clear', 'clear') if group == 0 else ('clear', 'set', 'set')):
            state = state | mask if operation == 'set' else state & ~mask
            snapshots.extend((state >> (64 * i)) & WORD for i in range(4))
        values = snapshots + snapshots[-4:] + [0xdedadead00000000 + seed + i for i in range(4)]
        values += [guard] * 4 + [start, length] + initial + [group, start + length]
        if row != (0, 0, *values):
            raise ValueError(f'bitmap range state differs: {group}/{seed}')
        lengths.add(length); starts.add(start); ends[start + length] += 1
        crossings += bool(length and start // 64 != (start + length - 1) // 64)
    return {'paired_cases': len(native), 'reported_words_per_case': 32,
            'expected_state_differences': 0, 'distinct_starts': len(starts),
            'distinct_lengths': len(lengths), 'word_crossings': crossings,
            'final_boundary_cases': ends[256],
            'scope': 'Bounded private bitmap slices and fixture guards; no general signed length, authority or concurrency proof.'}


def dynptr_views(native_log, bpf_log, dereference=False):
    native, bpf = cases(native_log), cases(bpf_log)
    states, bpf_states = cases(native_log, 'STATE', 16), cases(bpf_log, 'STATE', 16)
    keys = {(group, seed) for group in range(2) for seed in range(1024)}
    if set(native) != keys or native != bpf or set(states) != keys or states != bpf_states:
        raise ValueError('incomplete/different dynptr returns or states')
    if any(row != (0,) for row in native.values()):
        raise ValueError('dynptr fixture returned a nonzero status')
    histogram, views = Counter(), Counter()
    for (group, seed), row in states.items():
        null = bool(seed & 512)
        base = 0 if null else seed & 15
        size = 0 if null else 64 - base
        profile = (seed >> 4) & 15
        start, end, offset, length = 0, size, 0, 1
        if profile == 1: start = 1
        elif profile == 2: start, length = size, 0
        elif profile == 3: end, length = 0, 0
        elif profile == 4: start, end = 2, 1
        elif profile == 5: end = size + 1
        elif profile == 6: end = 1 << 32
        elif profile == 7: start = end = WORD
        elif profile == 8: start, end = WORD, 0
        elif profile == 9: start = size // 2
        elif profile == 10: start, end, offset = 1, 3, 1
        elif profile == 11: offset, length = size, 0
        elif profile == 12: offset = size
        elif profile == 13: offset, length = 1, size
        elif profile == 14: offset = 1 << 32
        elif profile == 15: length = 1 << 32
        code = -22 if null or start > end else -34 if end > size else 0
        after_size = end - start if code == 0 else size
        after_base = base + start if code == 0 else base
        before = int(not null and not group and length <= size and offset <= size - length)
        after = int(not null and not group and length <= after_size and offset <= after_size - length)
        byte = int(not null and not group and after_size >= 1)
        flags = 0x10000000 | (0x80000000 if group else 0)
        wanted = [0] * 40
        wanted[:21] = [flags | size, base, 1, before, before, code & 0xffffffff,
                      flags | after_size, after_base, 1, after, after, byte,
                      0 if null else (seed * 37 + (seed >> 8)) & 255,
                      start, end, offset, length, 1, 1, 1, 1]
        if dereference:
            wanted[12] = ((seed * 37 + after_base * 19 + (seed >> 8)) & 255) if byte else 0
            wanted[21] = 0 if null else (seed * 37 + (seed >> 8)) & 255
        for word in range(8):
            wanted[24 + word] = sum(((seed * 37 + (word * 8 + i) * 19 + (seed >> 8)) & 255)
                                    << (8 * i) for i in range(8))
        if row != tuple(wanted):
            raise ValueError(f'dynptr state differs: {group}/{seed}')
        histogram[code] += 1
        views['before_nonnull'] += before; views['after_nonnull'] += after
        views['byte_query_nonnull'] += byte
        views['valid_empty_views'] += bool(after and length == 0)
    return {'paired_cases': len(native), 'reported_words_per_case': 40,
            'expected_state_differences': 0, 'adjust_returns': dict(histogram),
            'views': dict(views), 'backing_byte_observations': len(native) * 64,
            'returned_views_dereferenced': dereference,
            **({'dereferenced_view_byte_observations': views['byte_query_nonnull']} if dereference else {}),
            'scope': ('Private LOCAL adjusted view byte access, descriptor transitions, pointer identities and original backing bytes; other kinds, authority and concurrency unproven.' if dereference else
                      'Private LOCAL descriptor transitions, pointer identities and original backing bytes; adjusted-view access, other kinds, authority and concurrency unproven.')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--dynptr-only', action='store_true')
    parser.add_argument('--dynptr-access', action='store_true',
                        help='review the recorded adjusted-byte access fixture state shape')
    args = parser.parse_args()
    result = {}
    reviews = [('v', lambda n, b: dynptr_views(n, b, args.dynptr_access))]
    if not args.dynptr_only:
        reviews.insert(0, ('u', bitmap_ranges))
    for lane, review in reviews:
        result[lane] = review((args.raw / (lane + '-native-kvm.log')).read_text(),
                              (args.raw / (lane + '-bpf-kvm.log')).read_text())
    (args.raw / 'state-review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
