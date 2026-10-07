"""Review recorded private tree reports; no traversal or admission inference."""
from collections import Counter
from closure_evidence import cases


def fixture_state(seed, result, successor):
    shape, color, bank = seed & 7, (seed >> 3) & 1, (seed >> 8) & 3
    state = [0]*40
    state[0] = 0 if seed & 16 else 1
    state[1] = 4 if seed & 32 else 3 if seed & 64 else 2 if seed & 128 else 1
    if successor and seed & 16:
        state[1] = 0
    state[2:6] = [result, shape, color, bank]
    # Check fixture relations, not the kernel traversal. Bank zero preserves
    # the original 256-case selection; the others are recorded fixture inputs.
    state[8:12] = [2 if shape & 1 else 0, 3 if shape & 2 else 0, 0, color]
    state[12:16] = [0, 4 if shape & 4 and shape & 1 else 0, 1 if shape & 1 else 0, color]
    state[16:20] = [4 if shape & 4 and not shape & 1 and shape & 2 else 0,
                    0, 1 if shape & 2 else 0, color]
    state[20:24] = [0, 0, 2 if shape & 4 and shape & 1 else
                    3 if shape & 4 and shape & 2 else 0, color]
    if shape & 4 and bank in (1, 2) and shape & 2:
        state[13] = 0
        state[16] = 4 if bank == 1 else 0
        state[17] = 4 if bank == 2 else 0
        state[22] = 3
    elif shape & 4 and bank == 3 and shape & 1:
        state[12], state[13] = 4, 0
    state[24:28] = [1]*4
    return tuple(state)


def review(native_log, bpf_log, successor, expanded=False):
    native, bpf = cases(native_log), cases(bpf_log)
    ns, bs = cases(native_log, 'STATE', 16), cases(bpf_log, 'STATE', 16)
    count = 1024 if expanded else 256
    expected = {(0, seed) for seed in range(count)}
    if set(native) != expected or native != bpf or set(ns) != expected or ns != bs:
        raise ValueError('missing or differing paired tree returns/states')
    distribution = Counter()
    for (index, seed), values in native.items():
        if len(values) != 1 or values[0] not in range(5):
            raise ValueError('invalid logical result identity')
        result = values[0]
        if ns[index, seed] != fixture_state(seed, result, successor):
            raise ValueError('fixture graph, parent preservation flags or unused words disagree')
        distribution[result] += 1
    return {'paired_cases': count, 'differences': 0, 'state_rows': count,
            'state_words_per_row': 40,
            'logical_result_counts': {str(key): value for key, value in sorted(distribution.items())},
            'full_parent_word_preservation_flags_per_case': 4,
            'unused_zero_words_per_case': 14 if expanded else 15,
            'scope': 'Reported logical identities, fixture relations, paired forty-word states and source-word equality flags. Not an independent traversal oracle, raw address snapshot, CFG coverage, concurrent lifetime or admission proof.'}
