"""Check recorded private queue fixture reports; no pointer or lifetime proof."""
from closure_evidence import cases


def expected(seed):
    padding = 0xa5934c7b ^ seed
    return (0, 0, padding << 32, ((~padding) & 0xffffffff) << 32,
            0x0008000800080008, 0x123456789abcdef0 ^ seed)


def review(native_log, bpf_log):
    native, bpf = cases(native_log), cases(bpf_log)
    keys = {(order, seed) for order in range(2) for seed in range(512)}
    if set(native) != keys or native != bpf:
        raise ValueError('missing or differing paired queue fixture reports')
    for (_, seed), values in native.items():
        if values != expected(seed):
            raise ValueError('lock words, padding, self-link flags or guards disagree')
    return {'paired_cases':1024, 'differences':0, 'shared_source_selections':2,
            'call_orders':2, 'reported_words_per_case':6,
            'scope':'Both constructors run in each case. Numeric fixture/padding/guard relations and zero reported self-link flags only; no independent raw pointer identity, dereference, source lowering, admission, shared ownership or concurrent ordering proof.'}
