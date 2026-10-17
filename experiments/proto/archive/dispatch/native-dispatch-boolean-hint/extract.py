#!/usr/bin/env python3
"""Retain every native timing and compare native Boolean-guard structure and probability hints."""
import argparse
import collections
import csv
import gzip
import json
from pathlib import Path

COHORTS = ['zero', 'groups']
DISTRIBUTIONS = ['hot0', 'hot7']
ORDERS = ['replayed', 'fresh']
DISPATCHES = ['tree', 'guard', 'hint']
COMPARISONS = [('guard', 'tree'), ('hint', 'guard'), ('hint', 'tree')]
STYLES = ['inline', 'shared']


def fields(line, strings):
    row = dict(p.split('=', 1) for p in line.split()[1:])
    return {k: v if k in strings else int(v) for k, v in row.items()}


def stats(values):
    values = sorted(values)
    assert len(values) == 101
    return dict(median=values[50], q25=values[25], q75=values[75], minimum=values[0], maximum=values[-1],
                positive_pairs=sum(v > 0 for v in values))


def extract(out, csv_dir):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    raw = gzip.decompress((out / 'timing.txt.gz').read_bytes()).decode()
    inputs, source, samples, groups, permutations, addresses, execution = [], {}, [], {}, {}, {}, []
    for line in raw.splitlines():
        if line.startswith('input '):
            row = fields(line, ['cohort', 'distribution']); inputs.append(row)
            source.setdefault((row['cohort'], row['distribution']), []).append(row)
        elif line.startswith('permutation '):
            row = fields(line, ['cohort', 'indices']); key = (row['cohort'], row['trial'])
            assert row['phase'] not in permutations.setdefault(key, {})
            permutations[key][row['phase']] = row['indices']
        elif line.startswith('address '):
            row = fields(line, ['name']); assert row['name'] not in addresses
            addresses[row['name']] = row['value']
        elif line.startswith('execution '):
            execution.append(fields(line, ['kind']))
        elif line.startswith('sample '):
            row = fields(line, ['cohort', 'distribution', 'order', 'dispatch', 'style'])
            assert row['iterations'] == 256
            assert row['sum'] == row['expected'] and row['observed'] == row['expected_observed']
            row.update(adjusted_cycles=row['cycles'] - row['cycles_base'], adjusted_ticks=row['ticks'] - row['ticks_base'])
            row.update(cycles_per_input=row['adjusted_cycles'] / 256, ticks_per_input=row['adjusted_ticks'] / 256)
            key = (row['cohort'], row['trial']); case = (row['distribution'], row['order'], row['dispatch'], row['style'])
            assert case not in groups.setdefault(key, {})
            groups[key][case] = row; samples.append(row)
    assert len(samples) == report['record']['correct_batches'] == 4848
    assert report['record']['bpf_loads'] == 0 and len(execution) == 1 and execution[0]['rc'] == 0
    assert report['guest_identity'] and report['timer_lines'] and len(inputs) == 1024
    functions = report['functions']
    assert len(functions) == len(addresses) == 23
    for fn in functions:
        fn['guest_address'] = addresses[fn['name']]
        assert fn['guest_address'] == fn['address']
        if fn['role'] == 'entry':
            assert set(fn['call_targets']) == {fn['style'] + '_rec' + str(i) for i in range(8)}
        fn['call_targets'] = ';'.join(fn['call_targets'])
    permutation_rows = []
    mask = (1 << 64) - 1
    for cohort in COHORTS:
        for distribution in DISTRIBUTIONS:
            records = source[(cohort, distribution)]
            assert [r['source_index'] for r in records] == list(range(256))
            histogram = collections.Counter(r['selector'] & 7 for r in records)
            assert [histogram[p] for p in range(8)] == ([228]+[4]*7 if distribution == 'hot0' else [4]*7+[228])
            for p in range(8):
                seeds = collections.Counter(r['seed'] for r in records if r['selector'] & 7 == p)
                assert len(seeds) == 4 and len(set(seeds.values())) == 1
        assert [(r['count'], r['seed']) for r in source[(cohort, 'hot0')]] == [
                (r['count'], r['seed']) for r in source[(cohort, 'hot7')]]
        for old, new in zip(source[(cohort, 'hot0')], source[(cohort, 'hot7')]):
            target = old['selector']
            assert new['selector'] == (7 if target == 0 else 0 if target == 7 else target)
        for trial in range(101):
            p = permutations[(cohort, trial)]
            assert set(p) == set(range(5)) and len(set(p.values())) == 5
            for encoded in p.values():
                assert len(encoded) == 512 and sorted(bytes.fromhex(encoded)) == list(range(256))
            permutation_rows.append(dict(cohort=cohort, trial=trial, distinct_warmup_orders=4,
                timed_matches_warmup_orders=0, timed=p[4]))
            round_ = groups[(cohort, trial)]
            assert set(round_) == {(f, o, d, s) for f in DISTRIBUTIONS for o in ORDERS for d in DISPATCHES for s in STYLES}
            assert sorted(r['position'] for r in round_.values()) == list(range(24))
            assert len({(r['cycles_base'], r['ticks_base']) for r in round_.values()}) == 1
            for distribution in DISTRIBUTIONS:
                last = source[(cohort, distribution)][bytes.fromhex(p[4])[-1]]
                expected = mask
                if last['count']:
                    expected = last['seed'] ^ ((0x9e3779b97f4a7c15 * ((last['selector'] & 7) + 1)) & mask)
                    for _ in range(last['count']): expected = (expected * 1664525 + 1013904223) & mask
                values = [r for (f, _, _, _), r in round_.items() if f == distribution]
                assert len({r['expected'] for r in values}) == 1
                assert all(r['expected_observed'] == expected for r in values)
    rows, warmup, dispatch, sharing, mismatch, identity = [], [], [], [], [], []
    for cohort in COHORTS:
        rounds = [groups[(cohort, t)] for t in range(101)]
        def cycles(r, distribution, order, d, style): return r[(distribution, order, d, style)]['cycles'] / 256
        for distribution in DISTRIBUTIONS:
            counts = [r['count'] for r in source[(cohort, distribution)]]
            for d in DISPATCHES:
                for style in STYLES:
                    for order in ORDERS:
                        values = [r[(distribution, order, d, style)] for r in rounds]
                        row = dict(cohort=cohort, distribution=distribution, dispatch=d, style=style, order=order,
                                   iterations=256, matched_batches=101, matched_final_fields=101,
                                   source_steps_per_batch=sum(counts),
                                   source_group8_calls_per_batch=sum(n // 8 for n in counts) if style == 'shared' else 0)
                        row.update({'cycles_' + k: v for k, v in stats([r['cycles_per_input'] for r in values]).items()})
                        row.update({'ticks_' + k: v for k, v in stats([r['ticks_per_input'] for r in values]).items()})
                        row['perf_multiplexed_samples'] = sum(r['enabled'] != r['running'] for r in values)
                        rows.append(row)
                    warmup.append(dict(cohort=cohort, distribution=distribution, dispatch=d, style=style,
                        comparison='fresh_minus_replayed', **stats([
                            cycles(r, distribution, 'fresh', d, style) - cycles(r, distribution, 'replayed', d, style) for r in rounds])))
                for order in ORDERS:
                    sharing.append(dict(cohort=cohort, distribution=distribution, dispatch=d, order=order,
                        comparison='shared_minus_inline', **stats([
                            cycles(r, distribution, order, d, 'shared') - cycles(r, distribution, order, d, 'inline') for r in rounds])))
            for style in STYLES:
                for order in ORDERS:
                    for left, right in COMPARISONS:
                        dispatch.append(dict(cohort=cohort, distribution=distribution, style=style, order=order,
                            comparison=left + '_minus_' + right, **stats([
                                cycles(r, distribution, order, left, style) - cycles(r, distribution, order, right, style) for r in rounds])))
        for style in STYLES:
            for order in ORDERS:
                for left, right in COMPARISONS:
                    mismatch.append(dict(cohort=cohort, style=style, order=order,
                        comparison='hot7_minus_hot0_' + left + '_minus_' + right,
                        **stats([(cycles(r, 'hot7', order, left, style) - cycles(r, 'hot7', order, right, style)) -
                                 (cycles(r, 'hot0', order, left, style) - cycles(r, 'hot0', order, right, style)) for r in rounds])))
                for d in DISPATCHES:
                    identity.append(dict(cohort=cohort, style=style, order=order, dispatch=d,
                        comparison='hot7_minus_hot0', **stats([
                            cycles(r, 'hot7', order, d, style) - cycles(r, 'hot0', order, d, style) for r in rounds])))
    result = dict(guest=report['guest_identity'], timers=report['timer_lines'], checked_batches=len(samples),
                  timings=rows, warmup_differences=warmup, dispatch_differences=dispatch,
                  sharing_differences=sharing, mismatch_contrasts=mismatch, identity_differences=identity,
                  negative_adjusted_cycles=sum(r['adjusted_cycles'] < 0 for r in samples),
                  negative_adjusted_ticks=sum(r['adjusted_ticks'] < 0 for r in samples))
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode(), compresslevel=6))
    if csv_dir:
        sample_rows = [{k: v for k, v in r.items() if k not in ['sum', 'expected', 'observed', 'expected_observed']} for r in samples]
        for row in sample_rows: row['matched'] = 1
        tables = [('samples.csv', sample_rows), ('inputs.csv', inputs), ('permutations.csv', permutation_rows),
                  ('results.csv', rows), ('warmup.csv', warmup), ('dispatch.csv', dispatch), ('sharing.csv', sharing),
                  ('mismatch.csv', mismatch), ('identity.csv', identity), ('functions.csv', functions), ('ir.csv', report['ir']), ('frontend.csv', report['frontend']), ('code.csv', report['code']), ('execution.csv', execution)]
        total = 0
        for name, values in tables:
            with (csv_dir / name).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(values[0]), lineterminator='\n')
                writer.writeheader(); writer.writerows(values)
            size = (csv_dir / name).stat().st_size; assert size <= 1_000_000; total += size
            print(name, len(values), 'rows', size, 'bytes')
        assert total <= 1_000_000
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args(); extract(args.out, args.csv_dir)
