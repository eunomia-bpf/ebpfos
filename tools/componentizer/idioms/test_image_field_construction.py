#!/usr/bin/env python3
"""Optional actual-call construction rows preserve ordinary field outputs."""
import argparse
import csv
import gzip
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    def run(name, command):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        with gzip.open(args.out / (name + '.log.gz'), 'wb') as output:
            output.write(json.dumps(dict(argv=command, returncode=result.returncode)).encode()
                         + b'\n' + result.stdout + result.stderr)
        result.check_returncode()

    source = args.out / 'construction.c'
    source.write_text('''
struct state { void *head, *tail; };
static struct state left, right;
static struct state *selected;
extern struct state *allocate(void);
__attribute__((noinline)) void initialize(struct state *s,void *value,void **other) {
  s->head=value;
  *other=0;
}
void *stack_disjoint(void *value) {
  struct state a,b;initialize(&a,value,&b.head);return a.head;
}
void *stack_alias(void *value) {
  struct state a;initialize(&a,value,&a.head);return a.head;
}
void *static_disjoint(void *value) {
  initialize(&left,value,&right.head);return left.head;
}
void *static_alias(void *value) {
  initialize(&left,value,&left.head);return left.head;
}
void *opaque_object(void *value) {
  struct state *a=allocate();initialize(a,value,&right.head);return a->head;
}
void *loaded_object(void *value) {
  initialize(selected,value,&right.head);return selected->head;
}
void *null_value(void) {
  initialize(&left,0,&right.head);return left.head;
}
void *integer_value(void) {
  initialize(&left,(void *)17,&right.head);return left.head;
}
''')
    common = ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-delete-null-pointer-checks']
    run('ir', common + ['-emit-llvm', '-c', source, '-o', args.out / 'source.bc'])
    run('btf', common + ['-c', source, '-o', args.out / 'types.o'])
    outputs = ('scalar.tsv', 'writes.tsv', 'pointers.tsv', 'facts.tsv', 'postconditions.tsv')
    command = [args.tool.resolve(), '--input', args.out / 'source.bc', '--btf', args.out / 'types.o',
               '--table', args.out / outputs[0], '--report', args.out / outputs[1],
               '--pointer-table', args.out / outputs[2], '--nullability', args.out / outputs[3],
               '--postconditions', args.out / outputs[4]]
    run('ordinary', command)
    original = {name: (args.out / name).read_bytes() for name in outputs}
    run('construction', command + ['--construction-calls', args.out / 'construction.tsv'])
    assert all((args.out / name).read_bytes() == data for name, data in original.items())
    rows = list(csv.DictReader((args.out / 'construction.tsv').open(), delimiter='\t'))
    head = {row['caller']: row for row in rows
            if row['callee'] == 'initialize' and row['field'] == 'head'}
    expected = dict(stack_disjoint='source', stack_alias='null', static_disjoint='source',
                    static_alias='null', opaque_object='unresolved', loaded_object='unresolved',
                    null_value='null', integer_value='integer_address')
    # LLVM may remove an unused internal zero-initialized pointer cell; that
    # still leaves a NULL actual object, not an actual storage capability.
    assert set(head) == set(expected), head
    for name, kind in expected.items():
        assert head[name]['return_value'] == kind, head[name]
        assert head[name]['read_promotion'] == '0', head[name]
    assert all(row['read_promotion'] == '0' for row in rows)
    assert all(row['effective_nullable'] == '1'
               for row in csv.DictReader((args.out / 'facts.tsv').open(), delimiter='\t'))
    recorded = (args.out / 'construction.tsv').read_bytes()
    run('repeat', command + ['--construction-calls', args.out / 'construction.tsv'])
    assert (args.out / 'construction.tsv').read_bytes() == recorded
    run('construction-only', command[:-2] + ['--construction-calls', args.out / 'construction.tsv'])
    assert (args.out / 'construction.tsv').read_bytes() == recorded
    assert all((args.out / name).read_bytes() == original[name] for name in outputs[:-1])
    summary = dict(cases=len(expected), rows=len(rows), default_outputs_unchanged=True,
                   optional_postconditions_unchanged=True, read_promotions=0)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
