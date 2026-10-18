#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exact source pointer union stores add destinations, never read facts."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = '''typedef unsigned long word;
struct node { int key; };
union slot { struct node *node; word bits; };
struct holder { word prefix; union slot value; word suffix; };
struct nested { struct holder cells[2]; };
struct plain { struct node *node; };
void pointer_store(struct holder *p,struct node *v){p->value.node=v;}
void volatile_store(struct holder *p,struct node *v){*(struct node *volatile *)&p->value.node=v;}
void null_store(struct holder *p,struct node *v){p->value.node=0;}
void selected_store(struct holder *p,struct node *v,struct node *w,int c){p->value.node=c?v:w;}
void nested_store(struct nested *p,struct node *v){p->cells[1].value.node=v;}
void integer_store(struct holder *p,word v){p->value.bits=v;}
void plain_store(struct plain *p,struct node *v){p->node=v;}
void atomic_store(struct holder *p,struct node *v){__atomic_store_n(&p->value.node,v,__ATOMIC_RELAXED);}
void foreign_store(struct holder *p,struct node __attribute__((address_space(1))) *v){*(struct node __attribute__((address_space(1))) **)&p->value.node=v;}
void outside_store(struct holder *p,struct node *v){*(struct node **)((char *)p+24)=v;}
void crossing_store(struct holder *p,struct node *v){*(struct node **)((char *)p+12)=v;}
'''
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True)
        commands.append(dict(argv=argv, rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        (out / (label + '.log')).write_bytes(result.stdout + result.stderr)
        result.check_returncode()

    (out / 'source.c').write_text(source)
    (out / 'reference.c').write_text(re.sub(
        r'(void \w+\([^\n]*\))\{[^}]*\}', r'\1{}', source))
    run('source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c',
                   out / 'source.c', '-o', out / 'source.bc'])
    run('reference', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c',
                      out / 'reference.c', '-o', out / 'reference.o'])
    original = hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest()
    added = {'pointer_store': {(8, 8)}, 'volatile_store': {(8, 8)},
             'null_store': {(8, 8)}, 'selected_store': {(8, 8)},
             'nested_store': {(32, 8)}}
    retained = {'integer_store': {(8, 8)}, 'plain_store': {(0, 8)},
                'atomic_store': set(), 'foreign_store': set(),
                'outside_store': set(), 'crossing_store': set()}
    checks = []
    for arm, tool in [('before', args.before), ('after', args.after),
                      ('repeat', args.after)]:
        argv = [tool.resolve(), '--input', out / 'source.bc',
                '--btf', out / 'reference.o']
        for flag, suffix in [('table', 'scalar'), ('load-table', 'fields'),
                             ('report', 'sites'), ('pointer-table', 'pointers'),
                             ('nullability', 'nulls'), ('field-hints', 'hints')]:
            argv += ['--' + flag, out / (arm + '.' + suffix)]
        run(arm, argv)
        with (out / (arm + '.fields')).open() as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        for name, spans in {**retained, **added}.items():
            actual = {(int(r['offset']), int(r['size'])) for r in rows
                      if r['function'] == name}
            expected = set() if arm == 'before' and name in added else spans
            assert actual == expected, (arm, name, actual, expected)
            checks.append(dict(arm=arm, function=name, spans=len(actual), passed=1))
    for suffix in ('scalar', 'pointers', 'nulls', 'hints'):
        assert (out / ('before.' + suffix)).read_bytes() == (
            out / ('after.' + suffix)).read_bytes(), suffix
    assert (out / 'after.fields').read_bytes() == (out / 'repeat.fields').read_bytes()
    assert hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest() == original
    with (out / 'checks.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(checks[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(checks)
    print('POINTER_UNION_CONTROLS 11 errors=0 read_promotions=0 source_unchanged=1')


if __name__ == '__main__':
    main()
