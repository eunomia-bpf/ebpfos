#!/usr/bin/env python3
"""Extract finite state-restoration outcomes without treating code undo as state undo."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PHASES = ['warm', 'pressure', 'after-code-action', 'source-repair', 'limit-restored', 'cleanup']


def read(base, name):
    return gzip.decompress((base / (name + '.gz')).read_bytes()).decode()


def rows(base, name):
    return list(csv.DictReader(io.StringIO(read(base, name))))


def write(category, name, data):
    if not data:
        return
    path = HERE / category / ('catalog-state-' + name + '.csv')
    with path.open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    if path.stat().st_size > 1_000_000:
        raise ValueError(str(path) + ' exceeds the extract limit')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    a = p.parse_args()
    collections = {name: [] for name in ['completions', 'states', 'cow', 'checks', 'entries',
                                          'admissions', 'requests', 'loads', 'jobs', 'hits',
                                          'misses', 'heartbeats', 'resources']}
    outputs = {}
    for summary_path in sorted(a.raw.rglob('summary.json.gz')):
        # The retained aggregate is an output of this reader, not another guest.
        if summary_path.parent == a.raw:
            continue
        base = summary_path.parent
        group = str(base.parent.relative_to(a.raw))
        arm = base.name
        kind, mode = arm.split('-')
        meta = dict(group=group, arm=arm, kind=kind, mode=mode)
        summary = json.loads(read(base, 'summary.json'))
        assert summary['errors'] == int(read(base, 'controller.rc')) == 0, base
        assert read(base, 'clock-before').strip() == read(base, 'clock-after').strip() == 'tsc'
        command = json.loads(read(base.parent, arm + '-command.json'))
        collections['completions'].append(dict(**meta, **summary, controller_rc=0,
                                              image_sha256=command['image_sha256']))
        for collection, filename in [('checks', 'checks.csv'), ('entries', 'entry-bytes.csv'),
                                     ('requests', 'switch.csv'), ('loads', 'loads.csv'),
                                     ('jobs', 'workloads.csv'), ('misses', 'observer-misses.csv')]:
            for row in rows(base, filename):
                collections[collection].append(dict(**meta, **row))
        for job in rows(base, 'workloads.csv'):
            outputs.setdefault(job['workload'], set()).add(
                read(base, 'work-' + job['sequence'] + '-' + job['workload'] + '.log'))
        state = rows(base, 'lifecycle.csv')
        cow = rows(base, 'state-cow.csv')
        assert [int(r['phase']) for r in state] == list(range(6)), base
        assert [int(r['phase']) for r in cow] == list(range(6)), base
        assert len({r['parent_pid'] for r in cow}) == 1
        assert len({r['child_pid'] for r in cow}) == 6
        for row in state:
            collections['states'].append(dict(**meta, phase_name=PHASES[int(row['phase'])], **row))
            assert int(row['data_ok']) == 1 and int(row['repair_errno']) == 0, (base, row)
        for row in cow:
            assert int(row['cow_ok']) == 1 and int(row['pages_checked']) == 24, (base, row)
            collections['cow'].append(dict(**meta, phase_name=PHASES[int(row['phase'])], **row))
        assert int(state[0]['arena_before']) == int(state[0]['arena_now']) - (16 if kind == 'policy' else 0)
        if kind == 'policy':
            assert [int(state[i]['probe_errno']) for i in [1, 2, 3, 4]] == [12, 12, 0, 0], base
            assert int(state[1]['rollback_triggered']) == 0
            assert int(state[2]['rollback_triggered']) == 1 and int(state[2]['active_version']) == 0
            assert state[1]['arena_now'] == state[2]['arena_now']
            assert state[1]['total_now'] == state[2]['total_now']
            assert state[2]['current_limit'] == state[3]['current_limit']
        else:
            assert all(int(r['probe_errno']) == int(r['rollback_triggered']) == 0 for r in state), base
        assert state[0]['arena_before'] == state[3]['arena_now']
        assert int(state[5]['remaining']) == 0
        assert state[4]['original_limit'] == state[4]['current_limit'] == state[5]['current_limit']
        vma_bytes = int(next(r['bytes'] for r in rows(base, 'type-sizes.csv')
                             if r['type'] == 'vm_area_struct'))
        extra = int(state[0]['arena_now']) - int(state[0]['arena_before'])
        collections['resources'].append(dict(**meta, initial_arena_vmas=state[0]['arena_before'],
            warm_arena_vmas=state[0]['arena_now'], warm_total_vmas=state[0]['total_now'],
            extra_arena_vmas=extra, vm_area_struct_bytes=vma_bytes,
            extra_vma_struct_bytes=extra * vma_bytes, pressure_limit=state[1]['current_limit'],
            pressure_errno=state[1]['probe_errno'], post_code_action_errno=state[2]['probe_errno'],
            post_code_action_arena_vmas=state[2]['arena_now'], repair_errno=state[3]['repair_errno'],
            repaired_probe_errno=state[3]['probe_errno'], repaired_arena_vmas=state[3]['arena_now'],
            final_limit=state[5]['current_limit'], final_remaining=state[5]['remaining']))
        if mode == 'counted':
            for row in rows(base, 'hits.csv'):
                collections['hits'].append(dict(**meta, **row))
        if kind != 'native':
            for label, actual in [('original', 'first'),
                                  ('original' if kind == 'identical' else 'revised', 'second'),
                                  ('faulty', 'faulty-replacement')]:
                prefix = 'is_mergeable_anon_vma-' + actual if actual != 'faulty-replacement' else actual
                text = read(base, prefix + '.verifier')
                processed = re.findall(r'processed (\d+) insns', text)
                bad = re.search(r'(\d+):[^\n]*\n(R\d+ invalid mem access[^\n]*)', text)
                checks = rows(base, 'checks.csv')
                refused = next(r for r in checks if r['check'] == 'faulty-real-replacement-rejected')
                assert processed, (base, prefix)
                if label == 'faulty':
                    assert bad and "'scalar'" in bad[2] and refused['passed'] == '1', base
                collections['admissions'].append(dict(**meta, body=label, slot=actual,
                    verdict='rejected' if label == 'faulty' else 'accepted',
                    processed_instructions=processed[-1], diagnostic_pc=bad[1] if bad else '',
                    diagnostic=bad[2] if bad else ''))
        beat_path = base / 'heartbeat.csv.gz'
        if beat_path.exists():
            beat = rows(base, 'heartbeat.csv')
            collections['heartbeats'].extend(dict(**meta, **r) for r in beat)
    assert len(collections['completions']) == 8
    assert all(r['passed'] == '1' for r in collections['checks'])
    assert all(r['matched'] == '1' for r in collections['entries'])
    assert all(int(r['recursion_misses']) == 0 for r in collections['misses'])
    assert all(int(r['rc']) == 0 for r in collections['jobs'])
    assert len({r['image_sha256'] for r in collections['completions']}) == 1
    assert all(len(values) == 1 for values in outputs.values())
    summary = dict(guests=8, jobs=len(collections['jobs']),
                   checks=len(collections['checks']), entry_checks=len(collections['entries']),
                   phases=len(collections['states']), cow_children=len(collections['cow']),
                   cow_page_writes=sum(int(r['pages_checked']) for r in collections['cow']),
                   resource_rollbacks=sum(r['step'] == 'resource-failure-rollback'
                                          for r in collections['requests']),
                   actual_faulty_rejections=sum(r['body'] == 'faulty' for r in collections['admissions']),
                   counted_parent_entries=sum(int(r['entries']) for r in collections['hits']),
                   fixed_output_variants={name: len(values) for name, values in sorted(outputs.items())},
                   allocations_freed=sum(r['phase'] == '5' and r['remaining'] == '0'
                                         for r in collections['states']))
    for name in ['completions', 'states', 'cow', 'checks', 'entries', 'admissions']:
        write('safety', name, collections[name])
    for name in ['requests', 'heartbeats']:
        write('switching', name, collections[name])
    for name in ['loads', 'jobs']:
        write('overhead', name, collections[name])
    for name in ['hits', 'misses']:
        write('coverage', name, collections[name])
    write('usefulness', 'resources', collections['resources'])
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
