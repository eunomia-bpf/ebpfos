#!/usr/bin/env python3
"""Real source inventories exercise every-writer field-contract refusals."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.hints import audit, proposals

SOURCE = '''struct leaf {unsigned long n;}; struct leaf target;
struct cell {unsigned long index; struct leaf *next;};
void set(struct cell *p,unsigned long x) {p->index=x&3; p->next=&target;}
unsigned long read(struct cell *p) {return p->index;}
unsigned long walk(struct cell *p) {return p->index;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('field-reader', 'protocol-reader', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, results = [], []

    def run(label, argv):
        q = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=q.returncode,
                             stdout=q.stdout, stderr=q.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        q.check_returncode()

    def check(name, condition):
        assert condition, name
        results.append(dict(check=name, passed=1, kvm_runs=0))

    def image(name, source):
        work = out / name
        work.mkdir(exist_ok=True)
        (work / 'source.c').write_text(source)
        for suffix, flags in [('o', []), ('bc', ['-emit-llvm'])]:
            run(name + '-' + suffix, ['clang-18', '-target', 'bpf', '-O1', '-g', *flags, '-c',
                                     work / 'source.c', '-o', work / ('source.' + suffix)])
        run(name + '-inventory', [sys.executable, str(ROOT / 'tools/compiler.py'), 'effects', 'image',
            '--input', work / 'source.bc', '--btf', work / 'source.o',
            '--field-reader', args.field_reader.resolve(), '--protocol-reader', args.protocol_reader.resolve(),
            '--cache', work / 'cache', '--output', work / 'effects.csv'])
        return work / 'effects.csv'

    original = image('original', SOURCE)
    with original.open() as stream:
        original_rows = list(csv.DictReader(stream))
    field = next(row for row in original_rows if row['kind'] == 'field_write' and row['field'] == 'index')
    slot = (int(field['btf_id']), int(field['offset']))
    contract = dict(btf_id=slot[0], offset=slot[1], property='unsigned_max=3')
    facts, _ = audit(original, [contract], out / 'original-checks.csv')
    check('closed_scalar_write_obligation', facts[slot]['source_writes_checked'])
    check('scalar_check_retains_width', field['bytes'] == '8')
    narrow, _ = audit(original, [dict(contract, property='unsigned_max=1')], out / 'narrow-checks.csv')
    check('upper_bound_is_not_a_counterexample', not narrow[slot]['source_writes_checked'] and
          narrow[slot]['violations'] == 0 and narrow[slot]['unknown_values'] == 1)
    legacy = out / 'missing-width.csv'
    with legacy.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=original_rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(dict(row, bytes='') if row['source'] == 'source_scalar_writer' else row
                         for row in original_rows)
    missing, _ = audit(legacy, [contract], out / 'missing-width-checks.csv')
    check('missing_width_refuses_range', not missing[slot]['source_writes_checked'] and missing[slot]['unknown_values'] > 0)
    duplicated = out / 'duplicate-assembly.csv'
    unknown = {name: '' for name in original_rows[0]}
    unknown.update(kind='unknown', function='@module', instruction='assembly', operation='module_assembly', read_promotion='0')
    with duplicated.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=original_rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows([*original_rows,
            dict(unknown, source='source_ir', detail='unresolved executable memory effects'),
            dict(unknown, source='source_writer_obligation', detail='count_domain=all_fields')])
    duplicate, unresolved = audit(duplicated, [contract], out / 'duplicate-assembly-checks.csv')
    check('duplicate_source_site_counts_once', unresolved['all_fields'] == 1)
    check('duplicate_source_site_still_blocks', not duplicate[slot]['source_writes_checked'])
    for name, source, expected, reason in [
        ('second-writer', SOURCE + 'void reset(struct cell *p){p->index=2;}', True, 'checked'),
        ('bad-second-writer', SOURCE + 'void reset(struct cell *p){p->index=128;}', False, 'violations'),
        ('bad-initializer', SOURCE + 'struct cell initial={32,0};', False, 'violations'),
        ('unknown-value', SOURCE.replace('x&3', 'x'), False, 'unknown_values'),
        ('partial-write', SOURCE + 'void reset(struct cell *p){*(unsigned char *)&p->index=255;}', False, 'unresolved'),
        ('opaque-writer', SOURCE + 'extern void opaque(struct cell *);void invoke(struct cell *p){opaque(p);}', False, 'unresolved'),
        ('atomic-add', SOURCE + 'void reset(struct cell *p){__atomic_fetch_add(&p->index,1,0);}', False, 'unknown_values'),
        ('compare-exchange', SOURCE + 'void reset(struct cell *p,unsigned long x){unsigned long old=0;__atomic_compare_exchange_n(&p->index,&old,x&3,0,0,0);}', True, 'checked'),
        ('bulk-copy', SOURCE + 'void reset(struct cell *p,struct cell *q){__builtin_memcpy(p,q,sizeof(*p));}', False, 'unknown_values'),
    ]:
        path = image(name, source)
        with path.open() as stream:
            actual = next(row for row in csv.DictReader(stream) if row['kind'] == 'field_write' and row['field'] == 'index')
        current = dict(contract, btf_id=int(actual['btf_id']), offset=int(actual['offset']))
        facts, _ = audit(path, [current], out / (name + '-checks.csv'))
        fact = facts[(current['btf_id'], current['offset'])]
        check(name, fact['source_writes_checked'] == expected and fact[reason] > 0)
        if name == 'second-writer':
            check('every_writer_checked', fact['writes'] == fact['checked'] == 2)
        if name == 'bad-initializer':
            check('initializers_checked', fact['initializers'] == 1)
    pointer = next(row for row in original_rows if row['kind'] == 'field_write' and row['field'] == 'next')
    ptr_contract = dict(btf_id=int(pointer['btf_id']), offset=int(pointer['offset']), property='nonnull')
    ptr, _ = audit(original, [ptr_contract], out / 'pointer-checks.csv')
    check('nonnull_write_obligation_only', ptr[(ptr_contract['btf_id'], ptr_contract['offset'])]['source_writes_checked'])
    null_image = image('null-write', SOURCE + 'void clear(struct cell *p){p->next=0;}')
    nulls, _ = audit(null_image, [ptr_contract], out / 'null-checks.csv')
    check('null_write_refused', not nulls[(ptr_contract['btf_id'], ptr_contract['offset'])]['source_writes_checked'])
    bulk = image('intermediate-bulk', SOURCE.replace('x&3', '512') +
                 'void fill(struct cell *p){__builtin_memset(p,1,sizeof(*p));}')
    with bulk.open() as stream:
        scalar = [row for row in csv.DictReader(stream) if row['kind'] == 'field_write' and row['field'] == 'index']
    bulk_slot = (int(scalar[0]['btf_id']), int(scalar[0]['offset']))
    final_maximum = max(int(row['maximum']) for row in scalar)
    bulk_facts, _ = audit(bulk, [dict(btf_id=bulk_slot[0], offset=bulk_slot[1],
                                    property='unsigned_max=' + str(final_maximum))], out / 'bulk-checks.csv')
    fact = bulk_facts[bulk_slot]
    check('final_words_do_not_prove_intermediate_bytes', fact['checked'] == 2 and not fact['closed_bound'] and
          fact['phases'] > 0 and not fact['source_writes_checked'])
    fields, uses, _, _ = proposals(original, {'read': 'index_range', 'walk': 'loop_bounds'})
    check('source_bounded_proposal', fields == [contract])
    check('retry_loop_not_selected', uses[slot] == {'read'})
    for name, item in [('unsupported-property', dict(contract, property='rcu')),
                       ('duplicate-field', None)]:
        try:
            audit(original, [item] if item else [contract, contract], out / (name + '.csv'))
        except ValueError:
            check(name, True)
        else:
            raise AssertionError(name)
    for path in out.glob('*-checks.csv'):
        with path.open() as stream:
            check(path.stem + '-no-read-promotion', all(row['read_promotion'] == '0' for row in csv.DictReader(stream)))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['check', 'passed', 'kvm_runs'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    print(json.dumps(dict(controls=len(results), kvm_runs=0)))


if __name__ == '__main__':
    main()
