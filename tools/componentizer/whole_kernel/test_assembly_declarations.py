#!/usr/bin/env python3
"""Scoped host checks for MC-named source prototypes; no admission claim."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

SOURCE = r'''
typedef unsigned long word;
__attribute__((used,noinline)) word named_leaf(word x) { return (x ^ 0x91827364UL) * 17; }
__attribute__((noinline)) word asm_forward(word x) {
    word y;
    asm volatile("call named_leaf" : "=a"(y) : "D"(x)
                 : "rcx", "rdx", "rsi", "r8", "r9", "r10", "r11", "cc", "memory");
    return y;
}
#ifndef EXECUTION_ONLY
__attribute__((used,noinline)) void local_target(void) { }
void local_label(void) { asm volatile("call local_target; local_target: nop" ::: "memory"); }
void unknown_target(void) { asm volatile("call unavailable_target" ::: "memory"); }
#endif
struct request { word argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct request *p) {
    word x = p->argument[0] ^ p->argument[1];
    word y = asm_forward(x);
    p->result = y;
    p->argument[2] ^= y;
    p->argument[3] += asm_forward(p->argument[4]);
    p->argument[4] = named_leaf(y);
    return 0;
}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('baseline', 'candidate', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, text=True, capture_output=True)
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    (a.out / 'control.c').write_text(SOURCE)
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', a.out / 'control.c',
                   '-o', a.out / 'source.bc'])
    selected = ('asm_forward', 'named_leaf', '__v_scalar_driver', 'local_label', 'unknown_target')
    ids = {}
    for arm in ('baseline', 'candidate'):
        units = a.out / (arm + '-units')
        run(arm + '-extract', [getattr(a, arm).resolve(), '--input', a.out / 'source.bc',
            '--out', units, *('--select-function=' + n for n in selected)])
        rows = list(csv.DictReader((units / 'functions-0.tsv').open(), delimiter='\t'))
        ids[arm] = {r['function']: r['id'] for r in rows}
        assert set(ids[arm]) == set(selected)
        for name in selected:
            text = run(arm + '-' + name, ['llvm-dis-18', units / (ids[arm][name] + '.bc'), '-o', '-'])
            if name == 'asm_forward':
                assert ('declare ' in text and '@named_leaf(' in text) == (arm == 'candidate')
                assert 'asm sideeffect "call named_leaf"' in text
            elif name == 'local_label':
                assert 'declare void @local_target' not in text
            elif name == 'unknown_target':
                assert 'declare void @unavailable_target' not in text
            elif arm == 'candidate':
                before = (a.out / ('baseline-' + name + '.log')).read_text()
                # Module IDs alone contain the arm's output path.
                assert text.splitlines()[1:] == before.splitlines()[1:]
    summary = dict(source_prototype_retained=True, local_labels_excluded=True,
                   unknown_targets_excluded=True, unaffected_units_identical=True,
                   source_instructions_unchanged=True, kvm_execution=False, ids=ids)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
