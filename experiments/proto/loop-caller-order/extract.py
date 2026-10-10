#!/usr/bin/env python3
"""Retain all samples and compare order and sharing within each trial."""
import argparse
import csv
import gzip
import json
from pathlib import Path

ORDERS = ['blocked', 'interleaved']
KINDS = ['bpf', 'native']
STYLES = ['inline', 'shared']
COHORTS = ['zero', 'small', 'groups', 'mixed']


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
    inputs, records, samples, groups = [], {}, [], {}
    for line in raw.splitlines():
        if line.startswith('input '):
            row = fields(line, ['cohort', 'order'])
            inputs.append(row)
            records.setdefault((row['cohort'], row['order']), []).append(row)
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
    assert len(samples) == report['record']['correct_batches'] == 3232
    assert len(inputs) == 2048 and report['guest_identity'] and report['timer_lines']
    # Complete-record permutation is the control: selector-only changes would change work.
    for cohort in COHORTS:
        reference = records[(cohort, 'blocked')]
        assert [r['source_index'] for r in reference] == list(range(256))
        for order in ORDERS:
            rows = records[(cohort, order)]
            assert [r['position'] for r in rows] == list(range(256))
            assert sorted(r['source_index'] for r in rows) == list(range(256))
            for row in rows:
                original = reference[row['source_index']]
                assert all(row[k] == original[k] for k in ['count', 'seed', 'selector'])
            assert rows[-1]['source_index'] == 255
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
                    counts = [r['count'] & 127 for r in records[(cohort, order)]]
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
            for style in STYLES:
                values = [(r[('interleaved', kind, style)]['cycles'] - r[('blocked', kind, style)]['cycles']) / 256 for r in rounds]
                order_pairs.append(dict(cohort=cohort, kind=kind, style=style, comparison='interleaved_minus_blocked',
                                        positive_pairs=sum(v > 0 for v in values), **stats(values)))
            values = [((r[('interleaved', kind, 'shared')]['cycles'] - r[('interleaved', kind, 'inline')]['cycles']) -
                       (r[('blocked', kind, 'shared')]['cycles'] - r[('blocked', kind, 'inline')]['cycles'])) / 256 for r in rounds]
            order_pairs.append(dict(cohort=cohort, kind=kind, style='shared_minus_inline', comparison='interleaved_minus_blocked_penalty',
                                    positive_pairs=sum(v > 0 for v in values), **stats(values)))
    result = dict(guest=report['guest_identity'], timers=report['timer_lines'], checked_batches=len(samples),
                  timings=rows, sharing_differences=sharing, order_differences=order_pairs,
                  negative_adjusted_cycles=sum(s['adjusted_cycles'] < 0 for s in samples),
                  negative_adjusted_ticks=sum(s['adjusted_ticks'] < 0 for s in samples))
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode(), compresslevel=6))
    if csv_dir:
        tables = [('samples.csv', samples), ('inputs.csv', inputs), ('results.csv', rows), ('sharing.csv', sharing),
                  ('order.csv', order_pairs), ('admission.csv', admissions), ('functions.csv', functions)]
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
