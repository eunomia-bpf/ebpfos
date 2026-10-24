#!/usr/bin/env python3
"""Exercise field writes, source protocol uses, cache reuse and invalidation."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from image import install_cache

SOURCE = r'''
struct cell { unsigned long n; struct cell *next; } object;
extern void spin_lock(struct cell *);
extern void spin_unlock(struct cell *);
extern void rcu_read_lock(void);
extern void rcu_read_unlock(void);
extern void refcount_inc(unsigned long *);
void update(struct cell *p,unsigned long x) {
 spin_lock(p); rcu_read_lock(); refcount_inc(&p->n);
 p->n=x&7; p->next=0; asm volatile("":::"memory"); p->next=&object;
 rcu_read_unlock(); spin_unlock(p);
}
void indirect(struct cell *p,void (*callback)(struct cell *)) { callback(p); }
void constant(struct cell *p) { p->n=5; }
void copy(struct cell *p) { __builtin_memset(p,0,sizeof(*p)); }
struct cell *exchange(struct cell *p) { return __atomic_exchange_n(&p->next,&object,0); }
int replace(struct cell *p,struct cell **old) { return __atomic_compare_exchange_n(&p->next,old,&object,0,0,0); }
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('field-reader', 'protocol-reader', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    r = a.out.resolve()
    r.mkdir(parents=True, exist_ok=True)
    commands, results = [], []
    def run(label, argv):
        argv = list(map(str, argv))
        q = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=q.returncode, stdout=q.stdout, stderr=q.stderr))
        (r / 'commands.json').write_text(json.dumps(commands, indent=2))
        q.check_returncode()
        return q.stdout
    def check(name, passed):
        assert passed, name
        results.append(dict(check=name, passed=1, kvm_runs=0))
    source = r / 'source.c'
    source.write_text(SOURCE)
    run('btf', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', source, '-o', r / 'source.o'])
    def compile_ir():
        run('ir', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', r / 'source.bc'])
    compile_ir()
    argv = [sys.executable, Path(__file__).with_name('image.py'), '--input', r / 'source.bc', '--btf', r / 'source.o',
            '--field-reader', a.field_reader.resolve(), '--protocol-reader', a.protocol_reader.resolve(),
            '--cache', r / 'cache', '--output', r / 'effects.csv', '--summary', r / 'summary.csv']
    first = json.loads(run('first', argv).splitlines()[-1])
    check('cache_miss', not first['cache_hit'])
    with (r / 'effects.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    check('every_definition', {x['function'] for x in rows if x['kind'] == 'function'} ==
          {'update', 'indirect', 'constant', 'copy', 'exchange', 'replace'})
    check('source_protocol_families', {x['kind'] for x in rows if x['function'] == 'update'} >=
          {'lock', 'rcu', 'refcount', 'call'})
    check('indirect_callee_remains_unknown', any(x['kind'] == 'call' and x['operation'] == 'indirect' for x in rows))
    check('masked_write_range', any(x['function'] == 'update' and x['field'] == 'n' and x['maximum'] == '7' for x in rows))
    check('exact_write_range', any(x['function'] == 'constant' and x['minimum'] == x['maximum'] == '5' for x in rows))
    scalar_writes = [x for x in rows if x['source'] == 'source_scalar_writer']
    check('every_scalar_write_has_width', scalar_writes and all(x['bytes'] in ('1', '2', '4', '8') for x in scalar_writes))
    check('scalar_write_width_matches_source', any(x['function'] == 'constant' and x['bytes'] == '8' for x in scalar_writes))
    writes = [x for x in rows if x['kind'] == 'field_write' and x['function'] == 'update' and x['field'] == 'next']
    check('individual_pointer_writes', len(writes) == 2 and len({x['instruction'] for x in writes}) == 2)
    check('null_write_retained', any(x['value_kind'] == 'null' for x in writes))
    check('exchange_is_new_word', any(x['function'] == 'exchange' and x['source'] == 'source_pointer_writer' for x in rows))
    check('conditional_compare_exchange', any(x['function'] == 'replace' and x['source'] == 'source_pointer_writer'
          and 'conditional=1' in x['detail'] for x in rows))
    check('bulk_effects_retained', any(x['kind'] == 'memory_effect' and x['operation'] == 'bulk_fill' for x in rows))
    check('no_read_promotions', all(x['read_promotion'] == '0' for x in rows))
    data = (r / 'effects.csv').read_bytes()
    second = json.loads(run('second', argv).splitlines()[-1])
    check('cache_hit_same_csv', second['cache_hit'] and second['image_csv'] == first['image_csv'] and
          data == (r / 'effects.csv').read_bytes())
    Path(first['image_csv']).unlink()
    check('saved_inventory_survives_cache_retirement', not (r / 'effects.csv').is_symlink() and
          data == (r / 'effects.csv').read_bytes())
    source.write_text(SOURCE.replace('p->n=5', 'p->n=1024'))
    compile_ir()
    changed = json.loads(run('changed', argv).splitlines()[-1])
    check('source_change_invalidates_cache', not changed['cache_hit'] and changed['image_csv'] != first['image_csv'])
    with (r / 'effects.csv').open() as stream:
        check('changed_range_visible', any(x['function'] == 'constant' and x['minimum'] == x['maximum'] == '1024'
                                          for x in csv.DictReader(stream)))
    budget = r / 'budget-controls'
    budget.mkdir(exist_ok=True)
    old, staged, target = [budget / name for name in ('old.csv', 'staged', 'target.csv')]
    old.write_bytes(b'original')
    staged.write_bytes(b'new')
    try:
        install_cache(staged, target, 10)
    except ValueError:
        check('cache_capacity_refuses_growth', not target.exists() and staged.exists() and old.read_bytes() == b'original')
    else:
        raise AssertionError('cache capacity was ignored')
    install_cache(staged, old, 3)
    check('cache_replacement_counts_new_size', old.read_bytes() == b'new' and not staged.exists())
    old.unlink()
    def publish(name):
        source = budget / name
        source.write_bytes(b'12345678')
        try:
            install_cache(source, budget / (name + '.csv'), 10)
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        allowed = list(pool.map(publish, ['one', 'two']))
    check('concurrent_cache_publications_keep_limit', sum(allowed) == 1 and
          sum(path.stat().st_size for path in budget.glob('*.csv')) == 8)
    with (r / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['check', 'passed', 'kvm_runs'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    print('shared image controls', len(results))


if __name__ == '__main__':
    main()
