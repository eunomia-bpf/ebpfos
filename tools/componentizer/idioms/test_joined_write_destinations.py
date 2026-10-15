#!/usr/bin/env python3
"""Destination joins name source writes without supplying pointer facts."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ['before', 'after', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, args):
        args = list(map(str, args))
        r = subprocess.run(args, capture_output=True)
        commands.append(dict(argv=args, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands))
        (a.out / (label + '.log')).write_bytes(r.stdout + r.stderr)
        r.check_returncode()

    cases = {
        'same': ('%join = select i1 %condition, ptr %p, ptr %p\n'
                 '%field = getelementptr i8, ptr %join, i64 16\n'
                 'store i64 7, ptr %field', {16}),
        'two': ('%join = select i1 %condition, ptr %p, ptr %q\n'
                '%field = getelementptr i8, ptr %join, i64 16\n'
                'store i64 7, ptr %field', {16}),
        'offsets': ('%last = getelementptr i8, ptr %q, i64 16\n'
                    '%join = select i1 %condition, ptr %p, ptr %last\n'
                    'store i64 7, ptr %join', {0, 16}),
        'nested': ('%last = getelementptr i8, ptr %q, i64 16\n'
                   '%inner = select i1 %condition, ptr %p, ptr %last\n'
                   '%join = select i1 %condition, ptr %inner, ptr %last\n'
                   'store i64 7, ptr %join', {0, 16}),
        'phi': ('br i1 %condition, label %left, label %right\n'
                'left: br label %joined\n'
                'right:\n%last = getelementptr i8, ptr %q, i64 16\n'
                'br label %joined\njoined:\n'
                '%join = phi ptr [%p, %left], [%last, %right]\n'
                'store i64 7, ptr %join', {0, 16}),
        'pointer': ('%join = select i1 %condition, ptr %p, ptr %q\n'
                    '%field = getelementptr i8, ptr %join, i64 8\n'
                    'store ptr %p, ptr %field', {8}),
        'unknown': ('%join = select i1 %condition, ptr %p, ptr %raw\n'
                    'store i64 7, ptr %join', set()),
        'null_arm': ('%join = select i1 %condition, ptr %p, ptr null\n'
                     'store i64 7, ptr %join', set()),
        'cycle': ('br label %loop\nloop:\n'
                  '%join = phi ptr [%p, %entry], [%join, %loop]\n'
                  'store i64 7, ptr %join\n'
                  'br i1 %condition, label %loop, label %done\ndone:', set()),
        'negative': ('%prior = getelementptr i8, ptr %q, i64 -8\n'
                     '%join = select i1 %condition, ptr %p, ptr %prior\n'
                     'store i64 7, ptr %join', set()),
        'overflow': ('%far = getelementptr i8, ptr %q, i64 9223372036854775807\n'
                     '%join = select i1 %condition, ptr %p, ptr %far\n'
                     '%field = getelementptr i8, ptr %join, i64 16\n'
                     'store i64 7, ptr %field', set()),
        'direct': ('%field = getelementptr i8, ptr %p, i64 16\n'
                   'store i64 7, ptr %field', {16}),
    }
    reference = 'struct node { unsigned long first;struct node *next;unsigned long last; };\n'
    reference += '\n'.join('void ' + n + '(struct node *p,struct node *q,void *raw,unsigned long which) {}'
                           for n in cases)
    (a.out / 'reference.c').write_text(reference)
    run('image', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c',
                  a.out / 'reference.c', '-o', a.out / 'image.o'])
    ir = 'target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"\n'
    for name, (body, _) in cases.items():
        ir += ('define void @' + name + '(ptr %p,ptr %q,ptr %raw,i64 %which) {\n'
               'entry:\n%condition = icmp ne i64 %which, 0\n' + body + '\nret void\n}\n')
    (a.out / 'source.ll').write_text(ir)
    run('source', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    original = hashlib.sha256((a.out / 'source.bc').read_bytes()).hexdigest()
    tables = {}
    for arm, tool in [('before', a.before), ('after', a.after), ('repeat', a.after)]:
        args = [tool.resolve(), '--input', a.out / 'source.bc', '--btf', a.out / 'image.o']
        for flag, suffix in [('table', 'scalar'), ('load-table', 'fields'), ('report', 'sites'),
                             ('pointer-table', 'pointers'), ('nullability', 'nulls')]:
            args += ['--' + flag, a.out / (arm + '.' + suffix)]
        run(arm, args)
        with (a.out / (arm + '.fields')).open() as f:
            tables[arm] = {(r['function'], int(r['offset']), int(r['size']))
                           for r in csv.DictReader(f, delimiter='\t')}
    assert tables['before'] <= tables['after'] == tables['repeat']
    for name, (_, expected) in cases.items():
        before = {(offset, size) for function, offset, size in tables['before'] if function == name}
        after = {(offset, size) for function, offset, size in tables['after'] if function == name}
        assert after == {(offset, 8) for offset in expected}, (name, before, after)
        assert before == ({(16, 8)} if name == 'direct' else set()), (name, before)
    for suffix in ['scalar', 'pointers', 'nulls']:
        assert (a.out / ('before.' + suffix)).read_bytes() == (a.out / ('after.' + suffix)).read_bytes(), suffix
    assert original == hashlib.sha256((a.out / 'source.bc').read_bytes()).hexdigest()
    result = dict(joined_writers=6, negative_writers=5, direct_control=1,
                  pointer_facts_unchanged=True, source_unchanged=True, idempotent=True)
    (a.out / 'checks.json').write_text(json.dumps(result))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
