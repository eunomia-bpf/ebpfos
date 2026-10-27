#!/usr/bin/env python3
"""Exercise field writes, source protocol uses, cache reuse and invalidation."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from image import cached_image, install_cache, publish_image, summarize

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
    def run(label, argv, expected=0, env=None):
        argv = list(map(str, argv))
        q = subprocess.run(argv, capture_output=True, text=True, env=env)
        commands.append(dict(label=label, argv=argv, rc=q.returncode, stdout=q.stdout, stderr=q.stderr))
        (r / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert q.returncode == expected, (label, q.returncode, q.stderr)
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
    argv = [sys.executable, str(Path(__file__).resolve().parents[2] / 'compiler.py'), 'effects', 'image', '--input', r / 'source.bc', '--btf', r / 'source.o',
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
    staged.write_bytes(b'oversized!!')
    try:
        install_cache(staged, target, 10)
    except ValueError:
        check('oversized_image_refuses_before_eviction', not target.exists() and staged.exists() and old.read_bytes() == b'original')
    else:
        raise AssertionError('cache capacity was ignored')
    staged.write_bytes(b'new')
    with install_cache(staged, target, 10) as snapshot:
        check('cache_capacity_evicts_old_image', not old.exists() and target.read_bytes() == b'new')
        staged.write_bytes(b'next')
        with install_cache(staged, target, 4) as replacement:
            check('same_key_replacement_keeps_active_snapshot', snapshot.read() == b'new' and replacement.read() == b'next')
    check('cache_replacement_counts_new_size', target.stat().st_size == 4 and not staged.exists())
    target.unlink()
    # Deliberately age three images without sleeps. The oldest two must go;
    # the newest old image and the incoming image fit exactly.
    aged = [budget / (name + '.csv') for name in ('oldest', 'middle', 'recent')]
    for index, path in enumerate(aged):
        path.write_bytes(b'123')
        os.utime(path, ns=(index + 1, index + 1))
    staged.write_bytes(b'12345')
    with install_cache(staged, target, 8):
        check('oldest_images_removed_first', not aged[0].exists() and not aged[1].exists() and aged[2].exists())
    os.utime(target, ns=(2, 2))
    os.utime(aged[2], ns=(1, 1))
    with cached_image(aged[2], 8):
        pass
    staged.write_bytes(b'12')
    fresh = budget / 'fresh.csv'
    with install_cache(staged, fresh, 8):
        check('cache_hit_refreshes_age', aged[2].exists() and not target.exists() and fresh.exists())
    # A lower budget trims an already-populated cache, including on a miss.
    check('cache_miss_trims_existing_excess', cached_image(budget / 'absent.csv', 2) is None and
          sum(path.stat().st_size for path in budget.glob('*.csv')) <= 2)
    fresh.unlink(missing_ok=True)
    barrier = Barrier(2)
    def publish(name):
        source = budget / name
        payload = name.encode().ljust(8, b'.')
        source.write_bytes(payload)
        with install_cache(source, budget / (name + '.csv'), 10) as snapshot:
            barrier.wait(timeout=10)
            publish_image(snapshot, r / (name + '-saved.csv'))
            return (r / (name + '-saved.csv')).read_bytes() == payload
    with ThreadPoolExecutor(max_workers=2) as pool:
        allowed = list(pool.map(publish, ['one', 'two']))
    check('concurrent_cache_publications_keep_limit', all(allowed) and
          sum(path.stat().st_size for path in budget.glob('*.csv')) == 8)
    check('evicted_producer_still_publishes_complete_csv', all((r / (name + '-saved.csv')).stat().st_size == 8
                                                            for name in ('one', 'two')))
    oversized = budget / 'oversized.csv'
    oversized.write_bytes(b'123456789')
    try:
        cached_image(oversized, 4)
    except ValueError:
        check('oversized_cached_image_trimmed_before_analysis', not oversized.exists() and
              sum(path.stat().st_size for path in budget.glob('*.csv')) <= 4)
    else:
        raise AssertionError('oversized cached image was accepted')
    # Use an actual six-function CSV after its cache name is removed. Both
    # the durable copy and summary must use the same open inode.
    current = Path(changed['image_csv'])
    expected_image = (r / 'effects.csv').read_bytes()
    with cached_image(current, 1_000_000) as snapshot:
        tiny = r / 'tiny-image'
        tiny.write_bytes(b'tiny')
        with install_cache(tiny, current.parent / 'tiny.csv', 4):
            pass
        check('active_csv_survives_name_eviction', not current.exists())
        publish_image(snapshot, r / 'saved-snapshot.csv')
        check('snapshot_file_mode_preserved', (r / 'saved-snapshot.csv').stat().st_mode & 0o777 ==
              os.fstat(snapshot.fileno()).st_mode & 0o777)
        snapshot.seek(0)
        summary = summarize(io.TextIOWrapper(snapshot, encoding='utf-8', newline=''), r / 'snapshot-summary.csv')
        check('evicted_csv_summary_and_output_agree', summary['functions'] == 6 and
              (r / 'saved-snapshot.csv').read_bytes() == expected_image)
    class Interrupted(io.BytesIO):
        def read(self, size=-1):
            if self.tell():
                raise OSError('interrupted copy control')
            return super().read(2)
    saved = r / 'copy-failure.csv'
    saved.write_bytes(b'prior report')
    try:
        publish_image(Interrupted(b'replacement'), saved)
    except OSError:
        check('failed_copy_preserves_prior_report', saved.read_bytes() == b'prior report' and
              not list(r.glob('copy-failure.csv.*.tmp')))
    else:
        raise AssertionError('interrupted copy was accepted')
    run('over-40GB-budget', argv + ['--cache-bytes', '40000000001'], expected=2)
    check('over_40GB_budget_refused', commands[-1]['rc'] == 2 and '40000000000' in commands[-1]['stderr'])
    run('output-inside-cache', argv + ['--output', r / 'cache' / 'alias.csv'], expected=2)
    check('durable_output_cannot_bypass_cache_budget', commands[-1]['rc'] == 2 and
          not (r / 'cache' / 'alias.csv').exists())
    run('summary-inside-cache', argv + ['--summary', r / 'cache' / 'summary.csv'], expected=2)
    check('summary_cannot_overwrite_cache_entries', commands[-1]['rc'] == 2 and
          not (r / 'cache' / 'summary.csv').exists())
    default_argv = argv[:]
    offset = default_argv.index('--cache')
    del default_argv[offset:offset + 2]
    environment = dict(os.environ, EBPFOS_EFFECTS_CACHE=str(r / 'default-cache'))
    default = json.loads(run('default-node-cache', default_argv, env=environment).splitlines()[-1])
    check('default_cache_uses_effects_node_root', Path(default['image_csv']).parent == r / 'default-cache' / 'images')
    check('cache_policy_does_not_change_inventory', (r / 'effects.csv').read_bytes() == expected_image)
    with (r / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['check', 'passed', 'kvm_runs'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    print('shared image controls', len(results))


if __name__ == '__main__':
    main()
