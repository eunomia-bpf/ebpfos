#!/usr/bin/env python3
"""Review population-count KVM observations; report code, never product lowering."""
import argparse
import json
from pathlib import Path


def cases(text):
    rows = [list(map(int, line.split()[1:])) for line in text.splitlines() if line.startswith('CASE ')]
    if len(rows) != 1024 or any(len(row) != 8 for row in rows):
        raise ValueError('expected 1,024 complete population-count observations')
    if {(r[0], r[1]) for r in rows} != {(f, s) for f in range(2) for s in range(512)}:
        raise ValueError('missing or duplicate function/seed cases')
    return rows


def review(native_text, bpf_text):
    for text in (native_text, bpf_text):
        if 'ASM_CPUS=4' not in text or 'ASM_RC=0' not in text:
            raise ValueError('incomplete four-vCPU guest')
    native, bpf = cases(native_text), cases(bpf_text)
    if native != bpf: raise ValueError('native/eBPF population-count observations differ')
    mask = (1 << 64) - 1
    for function, seed, result, untouched, value, tail0, tail1, tail2 in bpf:
        if seed < 64: expected = 1 << seed
        elif seed < 128: expected = mask ^ (1 << (seed - 64))
        elif seed == 128: expected = 0
        elif seed == 129: expected = mask
        else:
            expected = ((seed ^ 0x123456789abcdef0) * 0x9e3779b97f4a7c15) & mask
            expected = ((expected ^ (expected >> 29)) * 0xbf58476d1ce4e5b9) & mask
            expected ^= expected >> 31
        if value != expected or result != (value & (mask if function else 0xffffffff)).bit_count():
            raise ValueError(f'wrong arithmetic at function={function}, seed={seed}')
        if untouched or tail0 or tail1 or tail2:
            raise ValueError('unexpected result-state mutation')
    return {'paired_cases_reviewed': len(bpf), 'numeric_words_per_case': 8,
            'differences': 0, 'driver_input_arithmetic_matches': True,
            'population_count_matches': True, 'full_answer_words_match': True,
            'scope': 'Bounded scalar assembly fixture; no kernel caller or concurrency proof.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--producer',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    result=review((args.producer/'native-kvm.log').read_text(),(args.producer/'bpf-kvm.log').read_text())
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__ == '__main__': main()
