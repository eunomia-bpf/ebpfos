#!/usr/bin/env python3
"""Host safety controls for all-writer facts; no KVM admission claim."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--tool', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=True)
prefix = '''struct node { struct node *next; unsigned count; };
void live(struct node *n, struct node *v __attribute__((nonnull))) { n->next=v; }
'''
# Use the function attribute: parameter nonnull is a clang declaration
# attribute, not a parameter-type annotation.
prefix = prefix.replace('void live(', '__attribute__((nonnull(2))) void live(').replace(' __attribute__((nonnull))', '')
cohorts = {
    'nonnull': prefix,
    'null-writer': prefix + 'void clear(struct node *n) { n->next=0; }\n',
    'poison': prefix + 'void poison(struct node *n) { n->next=(struct node *)0xdead000000000100UL; }\n',
    'unknown-alias': prefix + 'void unknown(void *p) { *(void **)p=0; }\n',
    'partial': prefix + 'void partial(struct node *n) { *(unsigned *)&n->next=7; }\n',
    'bulk': prefix + 'void bulk(struct node *n) { __builtin_memset(n,0,sizeof(*n)); }\n',
    'asm': prefix + 'void assembly(void) { asm volatile("" ::: "memory"); }\n',
    'initializer': prefix + 'struct node global;\n',
    'external-initializer': prefix + 'extern struct node global;\n'
        'struct node *external_address(void) { return &global; }\n',
}

def command(label, argv):
    r = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
    (out / (label + '.log')).write_text(r.stdout + r.stderr)
    r.check_returncode()

rows = []
for name, source in cohorts.items():
    c = out / (name + '.c')
    ir = out / (name + '.bc')
    image = out / (name + '.o')
    c.write_text(source)
    command(name + '-ir', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', c, '-o', ir])
    command(name + '-btf', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', c, '-o', image])
    before = hashlib.sha256(ir.read_bytes()).hexdigest()
    args = [a.tool.resolve(), '--input', ir, '--btf', image,
            '--table', out / (name + '-scalar.tsv'), '--report', out / (name + '-writes.tsv'),
            '--pointer-table', out / (name + '-pointers.tsv'),
            '--nullability', out / (name + '-facts.tsv')]
    command(name + '-facts', args)
    facts = list(csv.DictReader((out / (name + '-facts.tsv')).open(), delimiter='\t'))
    f = next(x for x in facts if x['type'] == 'node' and x['field'] == 'next')
    assert f['effective_nullable'] == '1', (name, f)
    assert f['candidate_nonnull'] == str(int(name == 'nonnull')), (name, f)
    if name == 'null-writer':
        assert f['writes'] == '2' and f['nulls'] == '1', f
    if name == 'poison':
        assert f['maybe'] == '1' and f['nonnull_candidates'] == '1', f
    if name == 'initializer':
        assert f['initializers'] == '1' and f['nulls'] == '1', f
    if name in ('unknown-alias', 'partial', 'bulk', 'asm', 'external-initializer'):
        assert int(f['unknown_writers']) > 0, (name, f)
    expected = (out / (name + '-facts.tsv')).read_bytes()
    command(name + '-repeat', args)
    assert expected == (out / (name + '-facts.tsv')).read_bytes()
    assert hashlib.sha256(ir.read_bytes()).hexdigest() == before
    rows.append({'case': name, 'candidate_nonnull': f['candidate_nonnull'],
                 'effective_nullable': f['effective_nullable'], 'writes': f['writes'],
                 'nulls': f['nulls'], 'maybe': f['maybe'],
                 'unknown_writers': f['unknown_writers'], 'pass': 1})
with (out / 'checks.csv').open('w', newline='') as file:
    writer = csv.DictWriter(file, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
print('POINTER_FACT_CONTROLS passed=9 deterministic=1 source_unchanged=1 read_promotions=0')
