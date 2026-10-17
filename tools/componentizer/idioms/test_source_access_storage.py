#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Erased capture coordinates grant neither a pointer fact nor another writer."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    declaration = '''struct record { unsigned long head; struct record *next;
unsigned long tail; }; struct record keep;
'''
    source = declaration + '''
void scalar(void *frame,unsigned long n) {
  struct record *p=*(struct record **)frame;p->tail=n;
}
void pointer(void *frame,struct record *value) {
  struct record *p=*(struct record **)frame;p->next=value;
}
void atomic(void *frame,unsigned long n) {
  struct record *p=*(struct record **)frame;__atomic_fetch_add(&p->tail,n,0);
}
void volatile_store(void *frame,unsigned long n) {
  struct record *p=*(struct record **)frame;*(volatile unsigned long *)&p->tail=n;
}
void ordinary(struct record *p,unsigned long n) {p->tail=n;}
void first_field(void *frame,unsigned long n) {
  struct record *p=*(struct record **)frame;p->head=n;
}
void partial_pointer(void *frame,unsigned n) {
  struct record *p=*(struct record **)frame;*(unsigned *)((char *)&p->next+4)=n;
}
void outside(void *frame,unsigned long n) {
  struct record *p=*(struct record **)frame;p[1].tail=n;
}
void dynamic(void *frame,unsigned long n) {
  struct record *p=*(struct record **)frame;p[n].tail=n;
}
void negative(void *frame,unsigned long n) {
  struct record *p=*(struct record **)frame;p[-1].tail=n;
}
unsigned long reader(void *frame) {
  struct record *p=*(struct record **)frame;return p->tail;
}
const struct record immutable;
extern struct record absent;
__attribute__((optnone,noinline)) void constant_global(unsigned long n) {
  ((struct record *)&immutable)->tail=n;
}
void external_global(unsigned long n) {absent.tail=n;}
void mutable_global(unsigned long n) {keep.tail=n;}
void selected_global(void *frame,unsigned long n) {
  struct record *p=n ? (struct record *)&immutable : *(struct record **)frame;
  p->tail=n;
}
'''
    commands, results = [], []

    def run(label, argv):
        argv = list(map(str, argv))
        process = subprocess.run(argv, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=process.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        (out / (label + '.log')).write_bytes(process.stdout + process.stderr)
        process.check_returncode()

    (out / 'source.c').write_text(source)
    run('source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'source.bc'])
    run('reference', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', out / 'source.c', '-o', out / 'reference.o'])

    def analyze(label, tool, unit='source.bc', image='reference.o'):
        argv = [tool.resolve(), '--input', out / unit, '--btf', out / image]
        for flag, suffix in [('table', 'scalar'), ('report', 'sites'),
                             ('load-table', 'load'), ('pointer-table', 'pointers'),
                             ('nullability', 'facts')]:
            argv += ['--' + flag, out / (label + '.' + suffix)]
        run(label, argv)
        return list(csv.DictReader((out / (label + '.load')).open(), delimiter='\t'))

    digest = hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest()
    before = analyze('before', args.before)
    after = analyze('after', args.after)
    assert analyze('repeat', args.after) == after
    expected = dict(scalar={(16, 8)}, pointer={(8, 8)}, atomic={(16, 8)},
                    volatile_store={(16, 8)}, ordinary={(16, 8)}, mutable_global={(16, 8)})
    names = ['scalar', 'pointer', 'atomic', 'volatile_store', 'ordinary',
             'first_field', 'partial_pointer', 'outside', 'dynamic', 'negative', 'reader',
             'constant_global', 'external_global', 'mutable_global', 'selected_global']
    for name in names:
        actual = {(int(x['offset']), int(x['size'])) for x in after if x['function'] == name}
        previous = {(int(x['offset']), int(x['size'])) for x in before if x['function'] == name}
        assert actual == expected.get(name, set()), (name, actual)
        assert previous == (expected[name] if name in ['ordinary', 'mutable_global'] else set()), (name, previous)
        results.append(dict(case=name, before=len(previous), after=len(actual)))
    for suffix in ['scalar', 'pointers', 'facts', 'facts.hints.tsv',
                   'facts.hints.tsv.writers.tsv', 'facts.hints.tsv.writers.tsv.fields.tsv',
                   'facts.hints.tsv.writers.tsv.unknown.tsv']:
        assert (out / ('before.' + suffix)).read_bytes() == (out / ('after.' + suffix)).read_bytes(), suffix
    assert hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest() == digest

    # A physical GEP name is insufficient without a complete matching source
    # declaration. Equal allocation sizes and optimizer promises add no fact.
    for name, text in [
        ('renamed-member', source.replace('unsigned long head;', 'unsigned long changed;').replace('p->head', 'p->changed')),
        ('changed-extent', source.replace('unsigned long tail;', 'unsigned long tail,extra;')),
        ('different-record', source.replace('struct record', 'struct other')),
        ('changed-pointer-tag', source.replace('struct record *next;',
            'struct record __attribute__((btf_type_tag("percpu"))) *next;')),
    ]:
        (out / (name + '.c')).write_text(text)
        run(name + '-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / (name + '.c'), '-o', out / (name + '.bc')])
        rows = analyze(name, args.after, name + '.bc')
        assert not any(x['function'] in ['scalar', 'pointer', 'atomic', 'volatile_store'] for x in rows), (name, rows)
        results.append(dict(case=name, before=0, after=0))
    run('strip-debug', ['opt-18', '-passes=strip', out / 'source.bc', '-o', out / 'no-debug.bc'])
    rows = analyze('no-debug', args.after, 'no-debug.bc')
    assert not any(x['function'] in ['scalar', 'pointer', 'atomic', 'volatile_store'] for x in rows), rows
    results.append(dict(case='no-debug', before=0, after=0))
    foreign = declaration + '''void foreign_space(void *frame,unsigned long n) {
      typedef struct record __attribute__((address_space(1))) *foreign;
      foreign p=*(foreign *)frame;p->tail=n;
    }\n'''
    (out / 'foreign.c').write_text(foreign)
    run('foreign-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / 'foreign.c', '-o', out / 'foreign.bc'])
    rows = analyze('foreign', args.after, 'foreign.bc')
    assert not any(x['function'] == 'foreign_space' for x in rows), rows
    results.append(dict(case='foreign-space', before=0, after=0))
    # LLVM may merge equal physical records from separate C namespaces.
    # A conflicting complete debug declaration must not silently disappear.
    (out / 'other.c').write_text('''struct record {unsigned long changed;
      struct record *next;unsigned long tail;};
      unsigned long other(struct record *p){return p->tail;}\n''')
    run('other-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / 'other.c', '-o', out / 'other.bc'])
    run('conflicting-source', ['llvm-link-18', out / 'source.bc', out / 'other.bc', '-o', out / 'conflicting.bc'])
    rows = analyze('conflicting', args.after, 'conflicting.bc')
    assert not any(x['function'] in ['scalar', 'pointer', 'atomic', 'volatile_store'] for x in rows), rows
    results.append(dict(case='conflicting-declaration', before=0, after=0))
    (out / 'summary.json').write_text(json.dumps(results, indent=2))
    print('SOURCE_ACCESS_STORAGE_CONTROLS', len(results), 'source/writer facts unchanged; repeat identical')


if __name__ == '__main__':
    main()
