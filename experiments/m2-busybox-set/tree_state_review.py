"""Review recorded private tree reports; no traversal or admission inference."""
from collections import Counter
from closure_evidence import cases


def fixture_state(seed, result, successor):
    shape, color = seed & 7, (seed >> 3) & 1
    state = [0]*40
    state[0] = 0 if seed & 16 else 1
    state[1] = 4 if seed & 32 else 3 if seed & 64 else 2 if seed & 128 else 1
    if successor and seed & 16:
        state[1] = 0
    state[2:6] = [result, shape, color, 0]
    # Recorded 256-case fixture uses only bank zero. This checks fixture
    # relations and preservation observations, not the kernel traversal.
    state[8:12] = [2 if shape & 1 else 0, 3 if shape & 2 else 0, 0, color]
    state[12:16] = [0, 4 if shape & 4 and shape & 1 else 0, 1 if shape & 1 else 0, color]
    state[16:20] = [4 if shape & 4 and not shape & 1 and shape & 2 else 0,
                    0, 1 if shape & 2 else 0, color]
    state[20:24] = [0, 0, 2 if shape & 4 and shape & 1 else
                    3 if shape & 4 and shape & 2 else 0, color]
    state[24:28] = [1]*4
    return tuple(state)


def review(native_log, bpf_log, successor):
    native, bpf = cases(native_log), cases(bpf_log)
    ns, bs = cases(native_log, 'STATE', 16), cases(bpf_log, 'STATE', 16)
    expected = {(0, seed) for seed in range(256)}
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
    return {'paired_cases': 256, 'differences': 0, 'state_rows': 256,
            'state_words_per_row': 40,
            'logical_result_counts': {str(key): value for key, value in sorted(distribution.items())},
            'full_parent_word_preservation_flags_per_case': 4,
            'unused_zero_words_per_case': 15,
            'scope': 'Reported logical identities, fixture relations, paired forty-word states and source-word equality flags. Not an independent traversal oracle, raw address snapshot, CFG coverage, concurrent lifetime or admission proof.'}
