"""Review recorded private bitfield fixture states; no compiler code generation.

Expected states describe these bounded input fixtures. They are neither an
independent kernel implementation nor a proof for general objects or callers.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from closure_evidence import cases


def alps_state(seed):
    state = [(seed * 13 + byte * 29 + (seed >> 8)) & 255
             for byte in range(40)]
    if seed < 4096:
        # The disjoint packet supplies bits 0,1,2,4,5,6. Object low bits stay.
        state[36] = ((seed >> 8) & 3) | ((seed & 7) << 2) | ((seed & 0x70) << 1)
    else:
        # Packet byte 3 aliases object byte 36. Successive stores feed later
        # packet reads: final bits 2,4,5,6,7 all inherit original bit zero.
        state[36] = (seed & 3) | (0xf4 if seed & 1 else 0) | (8 if seed & 2 else 0)
    return tuple(state)


def kset_state(seed):
    state = [0] * 40
    for byte in range(8):
        state[byte] = 0 if byte < 4 else (seed * 37 + byte * 19 + (seed >> 8)) & 255
        state[8 + byte] = (1 if byte == 0 else 0 if byte < 4 else
                           ((seed & 0xf0) | 1) if byte == 4 else
                           (seed * 53 + byte * 23 + (seed >> 8)) & 255)
    # Four actual self-link comparisons and six unchanged NULL comparisons.
    state[20:30] = [1] * 10
    state[30:32] = [seed, seed & 255]
    return tuple(state)


def review(native_log, bpf_log, kind):
    count, expected = (4352, alps_state) if kind == 'alps' else (1024, kset_state)
    keys = {(0, seed) for seed in range(count)}
    returns = [cases(log) for log in (native_log, bpf_log)]
    states = [cases(log, 'STATE', 16) for log in (native_log, bpf_log)]
    if (set(returns[0]) != keys or set(states[0]) != keys or
            returns[0] != returns[1] or states[0] != states[1] or
            any(value != (0,) for value in returns[0].values())):
        raise ValueError('missing or different paired returns/states')
    for (_, seed), state in states[0].items():
        if state != expected(seed):
            raise ValueError(f'{kind} seed {seed}: fixture state differs')
    result = {'kind': kind, 'paired_cases': count, 'state_words_per_row': 40,
              'differences': 0, 'fixture_expectations_match': True,
              'scope': 'Bounded reported private bytes and pointer identities; '
                       'no shared lifetime, general bitfield or switching proof.'}
    if kind == 'alps':
        aliases = {seed: state[36] for (_, seed), state in states[0].items()
                   if seed >= 4096}
        # A concrete invalid optimization: merge six stores from one initial
        # packet snapshot despite the documented input/output alias.
        wrong = lambda seed: (seed & 3) | ((seed & 7) << 2) | ((seed & 0x70) << 1)
        result.update({'alias_cases': len(aliases),
                       'alias_result_counts': dict(Counter(aliases.values())),
                       'initial_snapshot_counterexample_cases':
                       sum(value != wrong(seed) for seed, value in aliases.items()),
                       'reported_byte_observations': count * 40})
    else:
        result.update({'reported_byte_observations': count * 16,
                       'reported_pointer_identity_observations': count * 10,
                       'prior_flag_patterns_per_bank': 256, 'banks': 4})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kind', choices=['alps', 'kset'], required=True)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--bpf', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = review(args.native.read_text(), args.bpf.read_text(), args.kind)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
