#!/usr/bin/env python3
"""Retain all samples and compare predictable, replayed and fresh orders."""
import argparse
import csv
import gzip
import json
from pathlib import Path

ORDERS = ['blocked', 'interleaved', 'shuffled_warm', 'shuffled_fresh']
KINDS = ['bpf', 'native']
STYLES = ['inline', 'shared']
COHORTS = ['zero', 'small', 'groups']


def stats(values):
    values = sorted(values)
    assert len(values) == 101
    return dict(median=values[50], q25=values[25], q75=values[75], minimum=values[0], maximum=values[-1])


def fields(line, strings):
    row = dict(part.split('=', 1) for part in line.split()[1:])
    return {key: value if key in strings else int(value) for key, value in row.items()}


def extract(out, csv_dir):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    raw = gzip.decompress((out / 'timing.txt.gz').read_bytes()).decode()
    inputs, records, samples, groups, permutations = [], {}, [], {}, {}
    for line in raw.splitlines():
        if line.startswith('input '):
            row = fields(line, ['cohort', 'order'])
            inputs.append(row)
            records.setdefault((row['cohort'], row['order']), []).append(row)
        if line.startswith('permutation '):
            row = fields(line, ['cohort', 'indices'])
            key = (row['cohort'], row['trial'])
            assert row['phase'] not in permutations.setdefault(key, {})
            permutations[key][row['phase']] = row['indices']
        if not line.startswith('sample '): continue
        row = fields(line, ['cohort', 'order', 'kind', 'style'])
        assert row['sum'] == row['expected'] and row['observed'] == row['expected_observed']
        row['adjusted_cycles'] = row['cycles'] - row['cycles_base']
        row['adjusted_ticks'] = row['ticks'] - row['ticks_base']
        row['cycles_per_input'] = row['adjusted_cycles'] / row['iterations']
        row['ticks_per_input'] = row['adjusted_ticks'] / row['iterations']
        key = (row['cohort'], row['trial'])
        case = (row['order'], row['kind'], row['style'])
        assert case not in groups.setdefault(key, {})
        groups[key][case] = row
        samples.append(row)
    assert len(samples) == report['record']['correct_batches'] == 4848
    assert len(inputs) == 1536 and report['guest_identity'] and report['timer_lines']
    # Complete-record permutation is the control: selector-only changes would change work.
    for cohort in COHORTS:
        reference = records[(cohort, 'blocked')]
        assert [r['source_index'] for r in reference] == list(range(256))
        for order in ORDERS[:2]:
            rows = records[(cohort, order)]
            assert [r['position'] for r in rows] == list(range(256))
            assert sorted(r['source_index'] for r in rows) == list(range(256))
            for row in rows:
                original = reference[row['source_index']]
                assert all(row[k] == original[k] for k in ['count', 'seed', 'selector'])
            assert rows[-1]['source_index'] == 255
    permutation_rows = []
    mask = (1 << 64) - 1
    for cohort in COHORTS:
        reference = records[(cohort, 'blocked')]
        for trial in range(101):
            phases = permutations[(cohort, trial)]
            assert set(phases) == set(range(5)) and len(set(phases.values())) == 5
            row = dict(cohort=cohort, trial=trial, distinct_warmup_orders=len({phases[i] for i in range(4)}),
                       timed_matches_warmup_orders=sum(phases[i] == phases[4] for i in range(4)))
            for phase in range(5):
                encoded = phases[phase]
                indices = list(bytes.fromhex(encoded))
                assert len(encoded) == 512 and sorted(indices) == list(range(256))
                if phase == 4: row['timed'] = encoded
            permutation_rows.append(row)
            last = reference[list(bytes.fromhex(phases[4]))[-1]]
            expected = mask
            if last['count']:
                expected = last['seed'] ^ ((0x9e3779b97f4a7c15 * ((last['selector'] & 7) + 1)) & mask)
                for _ in range(last['count']): expected = (expected * 1664525 + 1013904223) & mask
            # Shuffled modes time identical records, while the last record can vary.
            for kind in KINDS:
                for style in STYLES:
                    a = groups[(cohort, trial)][('shuffled_warm', kind, style)]
                    b = groups[(cohort, trial)][('shuffled_fresh', kind, style)]
                    assert a['expected_observed'] == b['expected_observed'] == expected
                    assert a['expected'] == b['expected'] == groups[(cohort, trial)][('blocked', kind, style)]['expected']
    admissions = [fields(line, ['style']) for line in raw.splitlines() if line.startswith('load ')]
    assert len(admissions) == 2 and all(row['rc'] == 0 for row in admissions)
    functions = []
    for style, meta in report['jit'].items():
        assert {f['name'] for f in meta['functions']} == {style + '_entry', *[style + '_rec' + str(i) for i in range(8)], *([style + '_group8'] if style == 'shared' else [])}
        for i, fn in enumerate(meta['functions']):
            end = meta['functions'][i + 1]['bpf_offset'] if i + 1 < len(meta['functions']) else meta['translated_slots']
            functions.append(dict(style=style, name=fn['name'], translated_offset=fn['bpf_offset'],
                                  translated_slots=end - fn['bpf_offset'], jit_bytes=fn['bytes']))
    rows, sharing, order_pairs = [], [], []
    for cohort in COHORTS:
        rounds = [groups[(cohort, t)] for t in range(101)]
        assert all(set(r) == {(o, k, s) for o in ORDERS for k in KINDS for s in STYLES} for r in rounds)
        for kind in KINDS:
            for r in rounds:
                assert len({(r[(o, kind, s)]['cycles_base'], r[(o, kind, s)]['ticks_base']) for o in ORDERS for s in STYLES}) == 1
            for order in ORDERS:
                for style in STYLES:
                    values = [r[(order, kind, style)] for r in rounds]
                    row = dict(cohort=cohort, order=order, kind=kind, style=style, samples=101, iterations=256,
                               matched_batches=101, matched_final_fields=101)
                    counts = [r['count'] & 127 for r in records[(cohort, 'blocked')]]
                    row.update(source_steps_per_batch=sum(counts),
                               source_group8_calls_per_batch=sum(n // 8 for n in counts) if style == 'shared' else 0,
                               source_inline_remainder_steps_per_batch=sum(n % 8 for n in counts))
                    row.update({'cycles_' + k: v for k, v in stats([v['cycles_per_input'] for v in values]).items()})
                    row.update({'ticks_' + k: v for k, v in stats([v['ticks_per_input'] for v in values]).items()})
                    row['perf_multiplexed_samples'] = sum(v['running'] != v['enabled'] for v in values)
                    if kind == 'bpf':
                        meta = report['jit'][style]; stat = report['verification'][style]['statistics'][-1]
                        row.update(translated_slots=meta['translated_slots'], jit_bytes=meta['jit_bytes'],
                                   processed_insns=stat['processed'], processed_limit=stat['limit'],
                                   max_states_per_insn=stat['max_states_per_insn'], total_states=stat['total_states'], peak_states=stat['peak_states'])
                    else:
                        row.update(translated_slots='', jit_bytes='', processed_insns='', processed_limit='', max_states_per_insn='', total_states='', peak_states='')
                    rows.append(row)
                values = [(r[(order, kind, 'shared')]['cycles'] - r[(order, kind, 'inline')]['cycles']) / 256 for r in rounds]
                sharing.append(dict(cohort=cohort, order=order, kind=kind, comparison='shared_minus_inline',
                                    positive_pairs=sum(v > 0 for v in values), **stats(values)))
            comparisons = [('interleaved', 'blocked'), ('shuffled_warm', 'blocked'),
                           ('shuffled_fresh', 'blocked'), ('shuffled_warm', 'interleaved'),
                           ('shuffled_fresh', 'interleaved'), ('shuffled_fresh', 'shuffled_warm')]
            for first, second in comparisons:
                for style in STYLES:
                    values = [(r[(first, kind, style)]['cycles'] - r[(second, kind, style)]['cycles']) / 256 for r in rounds]
                    order_pairs.append(dict(cohort=cohort, kind=kind, first=first, second=second, style=style,
                                            comparison='placement_cost', positive_pairs=sum(v > 0 for v in values), **stats(values)))
                values = [((r[(first, kind, 'shared')]['cycles'] - r[(first, kind, 'inline')]['cycles']) -
                           (r[(second, kind, 'shared')]['cycles'] - r[(second, kind, 'inline')]['cycles'])) / 256 for r in rounds]
                order_pairs.append(dict(cohort=cohort, kind=kind, first=first, second=second, style='shared_minus_inline',
                                        comparison='sharing_penalty', positive_pairs=sum(v > 0 for v in values), **stats(values)))
    result = dict(guest=report['guest_identity'], timers=report['timer_lines'], checked_batches=len(samples),
                  timings=rows, sharing_differences=sharing, order_differences=order_pairs,
                  negative_adjusted_cycles=sum(s['adjusted_cycles'] < 0 for s in samples),
                  negative_adjusted_ticks=sum(s['adjusted_ticks'] < 0 for s in samples))
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode(), compresslevel=6))
    if csv_dir:
        tables = [('inputs.csv', inputs), ('results.csv', rows), ('sharing.csv', sharing),
                  ('order.csv', order_pairs), ('admission.csv', admissions), ('functions.csv', functions)]
        for cohort in COHORTS:
            # Result values remain in raw; summary match counts retain their verdicts.
            sample_rows = [{k: v for k, v in r.items() if k not in ['sum', 'expected', 'observed', 'expected_observed']}
                           for r in samples if r['cohort'] == cohort]
            for row in sample_rows: row['matched'] = 1
            tables.append(('samples-' + cohort + '.csv', sample_rows))
            tables.append(('permutations-' + cohort + '.csv', [r for r in permutation_rows if r['cohort'] == cohort]))
        for name, values in tables:
            with (csv_dir / name).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(values[0]), lineterminator='\n')
                writer.writeheader(); writer.writerows(values)
            assert (csv_dir / name).stat().st_size <= 1_000_000
            print(name, len(values), 'rows', (csv_dir / name).stat().st_size, 'bytes')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    extract(args.out, args.csv_dir)
