#!/usr/bin/env python3
"""Extract real forked VMA calls, mm-local updates, COW and call-window costs."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
from file_report import read, rows
from field_report import decision


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--rebased', action='store_true', help='report measured identity counts for a new execution image')
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('field_report.py')),
                    '--run', str(a.run), '--out', str(a.out)], check=True)
    baseline = json.loads(read(a.run, 'baseline.json'))
    current = json.loads(read(a.run, 'current-functions.json'))
    assert len(baseline) == len(current) == 272
    originals = {r['function']: r for r in baseline}
    assert set(originals) == {r['function'] for r in current}
    equal = dict(objects=0, bitcode=0, write_tables=0, native_sites=0)
    for r in current:
        old = originals[r['function']]
        for name, left, right in [('objects', Path(old['object']), Path(r['object'])),
                                  ('bitcode', Path(old['object']).with_name('component-final.bc'), Path(r['object']).with_name('component-final.bc')),
                                  ('write_tables', Path(old['fields']), Path(r['fields']))]:
            matched = left.read_bytes() == right.read_bytes()
            if not a.rebased:
                assert matched
            equal[name] += int(matched)
        if not a.rebased:
            assert old['site'] == r['site']
        else:
            assert old['site']['native_btf_id'] == r['site']['native_btf_id']
        equal['native_sites'] += int(old['site'] == r['site'])
    inputs = json.loads(read(a.run, 'fork-inputs.json'))
    image_equal = []
    for arm in ['native', 'compiled']:
        old = json.loads(read(Path(inputs['baseline_run']), arm+'-command.json'))
        new = json.loads(read(a.run, arm+'-command.json'))
        image_equal.append(old['image_sha256'] == new['image_sha256'])
    if not a.rebased:
        assert all(image_equal)
    reuse = [dict(shared_functions=272, **equal, native_image_unchanged=int(image_equal[0]),
                  compiled_image_unchanged=int(image_equal[1]), recompiled_shared_functions=0)]
    if a.rebased:
        reuse[0]['reemitted_shared_functions'] = len(current)
    checks, updates, data, identities, samples, costs, outcomes = [], [], [], [], [], [], []
    for arm in ['native', 'compiled']:
        records = rows(a.run/arm, 'aligned.csv')
        assert not [r for r in records if r[0] == 'fork-error']
        tagged = {tag: [r for r in records if r[0] == 'fork-'+tag]
                  for tag in ['check', 'update', 'data', 'identity', 'cost', 'complete']}
        assert {k: len(v) for k, v in tagged.items()} == dict(check=216, update=48, data=48,
                                                             identity=48, cost=1536, complete=24)
        child_ids = set()
        for group in range(2):
            for test in range(12):
                version = (group+test//4) % 3
                shared, kind = (test//2) % 2, test % 2
                child, final = (version+1) % 3, (version+2) % 3

                def selected(tag):
                    return [r for r in tagged[tag] if r[1:3] == [str(group), str(test)]]

                done, = selected('complete')
                assert list(map(int, done[3:])) == [version, child, final, 1]
                actors = {r[3]: r for r in selected('identity')}
                assert len(actors) == 2
                parent_id, child_id = int(actors['parent'][4]), int(actors['child'][4])
                assert actors['child'][5] == str(parent_id)
                assert actors['parent'][6] == actors['child'][6] == str(parent_id)
                assert all(r[7:] == ['1000', '1000'] for r in actors.values())
                assert child_id not in child_ids
                child_ids.add(child_id)
                for r in actors.values():
                    identities.append(dict(arm=arm, group=group, test=test, role=r[3], pid=r[4],
                                           parent_pid=r[5], process_group=r[6], uid=r[7], euid=r[8]))
                expected_stages = {('parent', 'created'): version, ('parent', 'isolated'): version,
                                   ('parent', 'rebound'): final, ('parent', 'fresh'): final,
                                   ('child', 'inherited'): version, ('child', 'selected'): version,
                                   ('child', 'rebound'): child, ('child', 'isolated'): child,
                                   ('child', 'fresh'): child}
                observed = selected('check')
                assert len(observed) == len(expected_stages)
                assert {(r[3], r[4]) for r in observed} == set(expected_stages)
                inherited_base = next(int(r[11]) for r in observed if r[4] == 'created')
                inherited_address = inherited_base+4096
                for r in observed:
                    v = expected_stages[(r[3], r[4])]
                    address = int(r[8])
                    assert address % 65536 == (0 if kind else 4096)
                    base = int(r[11])
                    if r[4] != 'fresh':
                        assert base == inherited_base
                    step = {'inherited': 1, 'selected': 2, 'rebound': 3, 'isolated': 4}.get(r[4], 0)
                    assert address == base+4096+step*131072
                    expected = decision(v, shared, address)
                    assert list(map(int, r[5:8])) == [v, shared, kind]
                    assert r[9:11] == [str(expected), '1']
                    checks.append(dict(arm=arm, group=group, test=test, role=r[3], stage=r[4], version=v,
                                       shared=shared, aligned=kind, address=address, result=expected, passed=1))
                for role, target in [('parent', final), ('child', child)]:
                    update, = [r for r in selected('update') if r[3] == role]
                    assert list(map(int, update[4:6])) == [version, target] and int(update[6]) > 0
                    before_result = decision(version, shared, inherited_address)
                    after_result = decision(target, shared, inherited_address)
                    updates.append(dict(arm=arm, group=group, test=test, role=role, before=version,
                                        after=target, changed_vmas=int(update[6]), before_result=before_result,
                                        after_result=after_result, result_distinguishes_versions=int(before_result != after_result)))
                    datum, = [r for r in selected('data') if r[3] == role]
                    expected_byte = (0x60+group if shared else 0x40+group) if role == 'parent' else (0x80+group if shared else 0x60+group)
                    expected_alias = (0x60+group if role == 'parent' else 0x80+group) if shared else 0
                    assert list(map(int, datum[4:])) == [shared, 1048576+8*group, expected_byte,
                                                        expected_byte, expected_alias, expected_alias, 1]
                    data.append(dict(arm=arm, group=group, test=test, role=role, shared=shared,
                                     observed=expected_byte, alias=expected_alias, passed=1))
                    windows = [r for r in selected('cost') if r[3] == role]
                    assert len(windows) == 32 and {int(r[7]) for r in windows} == set(range(32))
                    for r in windows:
                        assert list(map(int, r[4:7])) == [target, shared, kind]
                        assert int(r[8]) == inherited_address and int(r[9]) == 1024
                        assert int(r[11]) == 1024*decision(target, shared, inherited_address) and int(r[12]) > 0
                        samples.append(dict(arm=arm, group=group, test=test, role=role, version=target,
                                            shared=shared, aligned=kind, window=int(r[7]), calls=1024,
                                            cycles=int(r[10]), tsc_khz=int(r[12]),
                                            ns_per_call=int(r[10])*1e6/1024/int(r[12])))
        for version in range(3):
            for shared in range(2):
                for kind in range(2):
                    selected_samples = [s for s in samples if s['arm'] == arm and
                                        (s['version'], s['shared'], s['aligned']) == (version, shared, kind)]
                    ns = sorted(s['ns_per_call'] for s in selected_samples)
                    assert len(ns) == 128
                    costs.append(dict(arm=arm, version=version, shared=shared, aligned=kind, windows=len(ns),
                                      calls_per_window=1024, median_ns_per_call=statistics.median(ns),
                                      p99_window_ns_per_call=ns[math.ceil(.99*len(ns))-1],
                                      max_window_ns_per_call=max(ns)))
        outcomes.append(dict(arm=arm, process_groups=2, fork_children=24, versions=3, actual_split_checks=216,
                             independent_mm_updates=48, shared_alias_checks=24, private_cow_checks=24,
                             distinct_result_updates=sum(r['result_distinguishes_versions'] for r in updates if r['arm'] == arm),
                             timed_calls=1536*1024, errors=0))
    for name, records in [('fork-checks', checks), ('fork-updates', updates), ('fork-data', data),
                          ('fork-identities', identities), ('fork-samples', samples), ('fork-costs', costs),
                          ('fork-outcomes', outcomes), ('reuse', reuse)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
