#!/usr/bin/env python3
"""Actual Clang cached-unit pointee drift; host differentials, no KVM claim."""
import argparse
import csv
from pathlib import Path
import shutil
import subprocess
import tempfile


CASES = {
    'fields': (
        'struct payload { long first; long value; };',
        'return p->value;', 'struct payload p = {100, x}; return foo(&p);',
        'struct payload { long value; long first; };', 'return p->value;'),
    'recursive': (
        'struct payload { struct payload *next; long first; long value; };',
        'return p->next->value;',
        'struct payload child = {0, 100, x}, p = {&child, 0, 0}; return foo(&p);',
        'struct payload { struct payload *next; long value; long first; };', 'return p->next->value;'),
    'array': (
        'struct payload { long values[2][2]; };',
        'return p->values[1][1];', 'struct payload p = {{{100, 100}, {100, x}}}; return foo(&p);',
        'struct payload { long values[4]; };', 'return p->values[1];'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-unit-pointees-') as directory:
        work = Path(directory)
        (work / 'members').write_text('foo\nroot\n')
        table = work / 'units.tsv'
        (work / 'oracle.c').write_text(r'''
#include <stdio.h>
extern long root(long);
int main(void) {
#ifdef STALE
  long value = root(7);
  printf("LK_STALE_POINTEE observed=%ld source_expected=7\n", value);
  return value != 100;
#else
  const long inputs[] = {-101, -1, 0, 1, 7, 101};
  for (unsigned i = 0; i < sizeof(inputs)/sizeof(inputs[0]); ++i)
    if (root(inputs[i]) != inputs[i]) return 1;
  puts("LK_POINTEE_HOST_DIFFERENTIAL cases=6");
  return 0;
#endif
}
''')
        common = ['--members', work / 'members', '--units', table,
                  '--out', work / 'linked.bc', '--graph', work / 'calls.tsv']
        for name, (shape, body, caller, changed, changed_body) in CASES.items():
            source = shape + '\n__attribute__((noinline)) long foo(struct payload *p) { ' + body + ' }\n'
            source += '__attribute__((noinline)) long root(long x) { ' + caller + ' }\n'
            bad = changed + '\n__attribute__((noinline)) long foo(struct payload *p) { ' + changed_body + ' }\n'
            (work / 'source.c').write_text(source)
            (work / 'changed.c').write_text(bad)
            for variant in ('source', 'changed'):
                run('clang', '-g', '-O1', '-emit-llvm', '-c', work / (variant + '.c'),
                    '-o', work / (variant + '.bc'))
                shutil.copy2(work / (variant + '.c'), args.out / (name + '-' + variant + '.c'))
            frozen = {variant: (work / (variant + '.bc')).read_bytes() for variant in ('source', 'changed')}
            # The unchanged source's oracle is x. A stale linked member reads
            # the initialized 100 instead, despite identical LLVM ptr ABIs.
            run('clang', work / 'oracle.c', work / 'source.bc', '-o', work / 'source-oracle')
            run(work / 'source-oracle')
            table.write_text('function\tunit\nfoo\tchanged.bc\nroot\tsource.bc\n')
            if args.before:
                run(args.before.resolve(), *common)
                run('clang', '-DSTALE', work / 'oracle.c', work / 'linked.bc', '-o', work / 'stale-oracle')
                run(work / 'stale-oracle')
            refusal = run(args.linker.resolve(), *common, ok=False)
            assert refusal.returncode and 'component unit source type mismatch: foo' in refusal.stderr, refusal.stderr
            (args.out / (name + '-refusal.log')).write_text(refusal.stderr)
            table.write_text('function\tunit\nfoo\tsource.bc\nroot\tsource.bc\n')
            run(args.linker.resolve(), *common)
            matching = (work / 'linked.bc').read_bytes()
            table.write_text('function\tunit\nroot\tsource.bc\nfoo\tsource.bc\n')
            run(args.linker.resolve(), *common)
            assert (work / 'linked.bc').read_bytes() == matching
            run('opt', '-passes=verify', work / 'linked.bc', '-disable-output')
            run('clang', work / 'oracle.c', work / 'linked.bc', '-o', work / 'matching-oracle')
            run(work / 'matching-oracle')
            rows = list(csv.DictReader((work / 'calls.tsv').open(), delimiter='\t'))
            assert rows == [{'caller': 'root', 'callee': 'foo', 'kind': 'compiled_direct'}], rows
            assert all((work / (variant + '.bc')).read_bytes() == data for variant, data in frozen.items())
            # Typedef spelling and producer file identities do not alter the
            # actual pointee contract. This passes after structural matching.
            if name == 'fields':
                alias = shape + '\ntypedef struct payload alternate;\n'
                alias += '__attribute__((noinline)) long foo(alternate *p) { ' + body + ' }\n'
                (work / 'alias.c').write_text(alias)
                run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'alias.c', '-o', work / 'alias.bc')
                table.write_text('function\tunit\nfoo\talias.bc\nroot\tsource.bc\n')
                run(args.linker.resolve(), *common)
                run('clang', work / 'oracle.c', work / 'linked.bc', '-o', work / 'alias-oracle')
                run(work / 'alias-oracle')
    print('LK_UNIT_POINTEES_HOST_PASS changed same-size fields, recursive pointees and array dimensions refused; matching layouts/typedef aliases pass 24 host comparisons; input order stable; cached inputs unchanged; KVM unmeasured')


if __name__ == '__main__':
    main()
