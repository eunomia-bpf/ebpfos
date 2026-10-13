#!/usr/bin/env python3
"""Returned source layout identifies writers without proving allocation facts."""
import argparse
import csv
import gzip
import hashlib
import json
import subprocess
from pathlib import Path

PREFIX = '''
struct record { int *pointer; unsigned long marker; };
extern void *raw(unsigned long);
'''
CASES = {
    'guarded-return': '''struct record *make(int *value) {
      struct record *p=raw(sizeof(*p)); if (!p) return 0;
      p->pointer=value; p->marker=7; return p;
    }''',
    'construction-null': '''struct record *make(int *value) {
      struct record *p=raw(sizeof(*p)); if (!p) return 0;
      p->pointer=0; p->marker=7; return p;
    }''',
    'nullable-return': '''struct record *make(int *value) {
      struct record *p=raw(sizeof(*p)); if (!p) return 0;
      p->pointer=value; p->marker=7; if (!value) return 0; return p;
    }''',
    'mixed-roots': '''struct record *make(int *value) {
      struct record *p=raw(sizeof(*p)), *q=raw(sizeof(*q));
      if (!p || !q) return 0; p->pointer=value; p->marker=7;
      return value?p:q;
    }''',
    'offset-return': '''struct record *make(int *value) {
      struct record *p=raw(sizeof(*p)*2); if (!p) return 0;
      p->pointer=value; p->marker=7; return p+1;
    }''',
    'integer-return': '''struct record *make(int *value) {
      struct record *p=raw(sizeof(*p)); if (!p) return 0;
      p->pointer=value; p->marker=7; return (void *)((unsigned long)p|1);
    }''',
    'null-only-return': '''struct record *make(int *value) {
      struct record *p=raw(sizeof(*p)); if (!p) return 0;
      p->pointer=value; p->marker=7; return 0;
    }''',
}
ACCEPT = {'guarded-return', 'construction-null', 'nullable-return'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    summary = []

    def run(label, argv):
        completed = subprocess.run(list(map(str, argv)), capture_output=True)
        (args.out / (label + '.log.gz')).write_bytes(gzip.compress(completed.stdout + completed.stderr))
        completed.check_returncode()

    def rows(path):
        return list(csv.DictReader(path.open(), delimiter='\t'))

    for name, code in CASES.items():
        out = args.out / name
        out.mkdir(exist_ok=True)
        (out / 'source.c').write_text(PREFIX + code)
        run(name + '-btf', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', out / 'source.c', '-o', out / 'reference.o'])
        run(name + '-ir', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'source.bc'])
        digest = hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest()

        def analyze(label, tool, btf='reference.o', source='source.bc'):
            run(name + '-' + label, [tool.resolve(), '--input', out / source, '--btf', out / btf,
                '--table', out / (label + '-scalar.tsv'), '--load-table', out / (label + '-load.tsv'),
                '--report', out / (label + '-sites.tsv'), '--pointer-table', out / (label + '-writers.tsv'),
                '--nullability', out / (label + '-facts.tsv')])
            return {kind: rows(out / (label + '-' + kind + '.tsv')) for kind in ['scalar', 'load', 'sites', 'writers', 'facts']}

        before = analyze('before', args.before)
        after = analyze('after', args.tool)
        assert analyze('repeat', args.tool) == after
        assert hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest() == digest
        assert not before['writers'] and not before['load'], before
        if name in ACCEPT:
            assert len(after['writers']) == 1 and len(after['facts']) == 1, after
            fact = after['facts'][0]
            assert fact['type'] == 'record' and fact['field'] == 'pointer' and fact['writes'] == '1', fact
            assert fact['effective_nullable'] == '1' and fact['candidate_nonnull'] == '0', fact
            assert int(fact['unknown_writers']) >= 3, fact
            assert fact['nulls'] == ('1' if name == 'construction-null' else '0'), fact
            assert len(after['load']) == 2 and len(after['scalar']) == 1, after
            marker = next(row for row in after['sites'] if row['status'] == 'field')
            assert marker['origin'] == 'returned_object_layout' and marker['field_or_reason'] == 'marker', marker
        else:
            assert not after['writers'] and not after['load'] and not after['scalar'], after
        summary.append(dict(case=name, writers=len(after['writers']), storage_fields=len(after['load']), passed=True))
        if name == 'guarded-return':
            # Same-sized nominally different records and changed qualifiers
            # cannot substitute for the original native return declaration.
            for control, alternate in {
                'different-record': (PREFIX + code).replace('struct record', 'struct other'),
                'changed-qualifier': PREFIX + code.replace('struct record *make', 'const struct record *make'),
            }.items():
                (out / (control + '.c')).write_text(alternate)
                run(control + '-btf', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', out / (control + '.c'), '-o', out / (control + '.o')])
                refused = analyze(control, args.tool, btf=control + '.o')
                assert not refused['writers'] and not refused['load'], refused
                summary.append(dict(case=control, writers=0, storage_fields=0, passed=True))
            run('no-debug-ir', ['clang-18', '-O1', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'no-debug.bc'])
            refused = analyze('no-debug', args.tool, source='no-debug.bc')
            assert not refused['writers'] and not refused['load'], refused
            summary.append(dict(case='no-debug', writers=0, storage_fields=0, passed=True))
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print('RETURNED_OBJECT_WRITERS', len(summary))


if __name__ == '__main__':
    main()
