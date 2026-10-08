#!/usr/bin/env python3
"""Callers, rather than callee dereferences, establish private input contracts."""
import argparse
import json
from pathlib import Path
import re
import subprocess

SOURCE = r'''
typedef unsigned long word;
struct record { word value; };
typedef word (*callback)(struct record *);
callback saved;
extern struct record weak __attribute__((weak));
#define PRIVATE static __attribute__((noinline))
PRIVATE word inner(struct record *p) { return p->value; }
PRIVATE word ignored_leaf(struct record *p, word n) { return n; }
PRIVATE word ignored_outer(struct record *p, word n) { return ignored_leaf(p, n); }
PRIVATE word outer(struct record *p) { return inner(p) + 1; }
PRIVATE word unknown(struct record *p) { return p->value + 2; }
PRIVATE word nullable(struct record *p) { return p->value + 3; }
PRIVATE word escaped(struct record *p) { return p->value + 4; }
PRIVATE word weak_input(struct record *p) { return p->value + 5; }
PRIVATE word metadata_escape(struct record *p) { return p->value + 9; }
PRIVATE word alias_target(struct record *p) { return p->value + 8; }
PRIVATE word guarded_inner(struct record *p) { p->value += 11; return p->value; }
PRIVATE word guarded_outer(struct record *p) { return guarded_inner(p) + 1; }
PRIVATE word mixed_input(struct record *p) { return p->value + 12; }
PRIVATE word after_merge(struct record *p) { return p->value + 13; }
PRIVATE word after_dereference(struct record *p) { return p->value + 14; }
word guarded_driver(struct record *p) {
 if (!p) return 0;
 return guarded_outer(p);
}
word mixed_driver(struct record *p, word n) {
 word r = 0;
 if (p) r = mixed_input(p);
 if (n) r += mixed_input(p);
 return r;
}
word merged_driver(struct record *p, word n) {
 if (!p) --n;
 return after_merge(p) + n;
}
word dereferenced_driver(struct record *p) {
 word v = p->value;
 return after_dereference(p) + v;
}
word public_alias(struct record *) __attribute__((alias("alias_target")));
PRIVATE word self_argument(callback fn, struct record *p) { saved = fn; return p->value + 6; }
word public_input(struct record *p) { return p->value + 7; }
word driver(struct record *p, word n) {
 struct record local = {n};
 saved = escaped;
 return outer(&local) + unknown(p) + nullable(n ? &local : (struct record *)0) +
   escaped(&local) + weak_input(&weak) + public_input(&local) +
   self_argument((callback)self_argument, &local) + alias_target(&local) +
   ignored_outer(&local, n) + metadata_escape(&local);
}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--units', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    (a.out / 'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-target', 'bpf', '-O0', '-Xclang', '-disable-O0-optnone',
        '-fno-delete-null-pointer-checks', '-g', '-emit-llvm', '-c', a.out / 'source.c',
        '-o', a.out / 'source.bc'])
    run('ssa', ['opt-18', '-passes=sroa,verify', a.out / 'source.bc', '-o', a.out / 'ssa.bc'])
    before = run('before', ['llvm-dis-18', a.out / 'ssa.bc', '-o', '-'])
    # Bound indirect-target sets retain function references in metadata rather
    # than SSA uses. They are still escaping interfaces for this analysis.
    (a.out / 'metadata-input.ll').write_text(before +
        '\n!v.targets = !{!999999}\n!999999 = !{ptr @metadata_escape}\n')
    run('metadata-input', ['opt-18', '-passes=verify', a.out / 'metadata-input.ll', '-o', a.out / 'ssa.bc'])
    assert 'null_pointer_is_valid' in before
    pipeline = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-callsite-contracts,verify']
    run('lower', [*pipeline, a.out / 'ssa.bc', '-o', a.out / 'lower.bc'])
    after = run('after', ['llvm-dis-18', a.out / 'lower.bc', '-o', '-'])
    headers = {name: header for header, name in re.findall(r'(define[^\n]*@([^ (]+)[^\n]*)', after)}
    for name in ('inner', 'outer', 'guarded_inner', 'guarded_outer'):
        assert 'ptr noundef nonnull' in headers[name], headers[name]
    for name in ('unknown', 'nullable', 'escaped', 'weak_input', 'public_input', 'self_argument', 'alias_target', 'ignored_leaf', 'ignored_outer', 'metadata_escape',
                 'mixed_input', 'after_merge', 'after_dereference'):
        assert 'nonnull' not in headers[name], headers[name]
    run('body-diff', ['llvm-diff-18', a.out / 'ssa.bc', a.out / 'lower.bc'])
    run('repeat', [*pipeline, a.out / 'lower.bc', '-o', a.out / 'twice.bc'])
    assert 'nonnull_arguments=0' in (a.out / 'repeat.log').read_text()
    assert (a.out / 'lower.bc').read_bytes() == (a.out / 'twice.bc').read_bytes()
    # Exercise the same rule through WK's whole-image preparation and its
    # real extraction path; the exported root must retain the inferred formal.
    run('prepare', [a.units.resolve(), '--input', a.out / 'ssa.bc', '--out', a.out / 'prepared', '--prepare'])
    prepared = a.out / 'prepared/linked.bc'
    prepared_ir = run('prepared-ir', ['llvm-dis-18', prepared, '-o', '-'])
    assert 'nonnull' not in re.search(r'define[^\n]*@alias_target\([^\n]*', prepared_ir)[0]
    run('inventory', [a.units.resolve(), '--input', prepared, '--out', a.out / 'inventory', '--inventory'])
    lines = (a.out / 'inventory/functions-0.tsv').read_text().splitlines()[1:]
    index = next(line.split('\t')[0] for line in lines if line.split('\t')[1] == 'guarded_inner')
    run('extract', [a.units.resolve(), '--input', prepared, '--out', a.out / 'extracted', '--start', index, '--count', '1'])
    unit = next((a.out / 'extracted').glob('*.bc'))
    extracted = run('unit', ['llvm-dis-18', unit, '-o', '-'])
    assert re.search(r'define[^\n]*@guarded_inner\(ptr[^\n]*nonnull', extracted)
    summary = dict(all_callers_required=True, transitive_private_inputs=True,
        public_unknown_nullable_weak_and_escaped_excluded=True,
        self_function_argument_counts_as_escape=True, callee_dereference_is_not_evidence=True,
        metadata_targets_count_as_escape=True,
        dominating_guards_propagate=True, mixed_and_merged_paths_excluded=True,
        caller_dereference_is_not_evidence=True,
        ignored_forwarding_graphs_keep_zero_extent=True,
        bodies_unchanged=True, idempotent=True, extracted_global_keeps_contract=True,
        stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
