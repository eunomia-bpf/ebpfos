#!/usr/bin/env python3
"""Real LLVM CFG controls for alternative scope sites and unresolved effects."""
import argparse
import csv
from pathlib import Path
import subprocess


SOURCE = r'''
extern void bpf_preempt_disable(void);
extern void bpf_preempt_enable(void);
volatile unsigned long marker;
__attribute__((noinline)) void open(unsigned long value) {
    if (value & 1) { bpf_preempt_disable(); marker = value; }
    else { marker = value; bpf_preempt_disable(); }
}
__attribute__((noinline)) void close(unsigned long value) {
    if (value & 1) { bpf_preempt_enable(); marker = value; }
    else { marker = value; bpf_preempt_enable(); }
}
int balanced(unsigned long value) { open(value); close(value); return value; }
__attribute__((noinline)) void unequal(unsigned long value) {
    if (value & 1) bpf_preempt_disable();
}
int unequal_caller(unsigned long value) { unequal(value); bpf_preempt_enable(); return value; }
__attribute__((noinline)) void nested_unequal(unsigned long value) {
    bpf_preempt_disable();
    if (value & 1) bpf_preempt_disable();
}
__attribute__((noinline)) void cyclic(unsigned long value) {
    while (marker) { bpf_preempt_disable(); marker = value; bpf_preempt_enable(); }
}
__attribute__((noinline)) void recursive(unsigned long value) {
    if (marker) { recursive(value); marker = value; }
    bpf_preempt_disable();
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = out / 'control.c'
    source.write_text(SOURCE)
    logs = []

    def run(*command):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        assert result.returncode == 0, logs[-1]

    run('clang', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', source, '-o', out / 'input.bc')
    names = ('open', 'close', 'balanced', 'unequal', 'unequal_caller',
             'nested_unequal', 'cyclic', 'recursive')
    (out / 'members.txt').write_text('\n'.join(names) + '\n')
    run(args.inventory.resolve(), '--input', out / 'input.bc', '--members', out / 'members.txt',
        '--effects', out / 'effects.tsv', '--pairs', out / 'pairs.tsv')
    effects = {r['function']: r for r in csv.DictReader((out / 'effects.tsv').open(), delimiter='\t')}
    for symbol, count in [('open', 'preempt_opens'), ('close', 'preempt_closes')]:
        assert effects[symbol]['status'] == 'caller-held-explicit-effects', effects[symbol]
        assert effects[symbol][count] == '1', effects[symbol]
    assert effects['balanced']['status'] == 'balanced-explicit-effects'
    for symbol in names[3:]:
        assert effects[symbol]['status'] == 'unresolved', effects[symbol]
    pairs = list(csv.DictReader((out / 'pairs.tsv').open(), delimiter='\t'))
    assert len(pairs) == 4, pairs
    assert {r['entry'] for r in pairs} == {'balanced'}
    assert {r['open_function'] for r in pairs} == {'open'}
    assert {r['close_function'] for r in pairs} == {'close'}
    assert len({r['open_site'] for r in pairs}) == len({r['close_site'] for r in pairs}) == 2
    print('LK_SCOPE_EFFECTS_HOST_PASS alternative open/close sites retained; unequal depths, CFG loops and recursion unresolved; pair combinations are placement candidates; KVM unmeasured')


if __name__ == '__main__':
    main()
