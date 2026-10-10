#!/usr/bin/env python3
"""Retain every timing sample and summarize paired hardware-cycle differences."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def stats(values):
    values = sorted(values)
    return dict(median=values[50], q25=values[25], q75=values[75], minimum=values[0], maximum=values[-1])


def source_counts(cohort, iterations):
    masks = [65, 67, 71, 79, 87, 95, 111, 127]
    counts = []
    for i in range(iterations):
        index = i & 255
        n = 0 if cohort == 'zero' else 15 if cohort == 'remainder' else 112 if cohort == 'groups' else index & 127
        counts.append(n & masks[(index >> 4) & 7])
    return sum(counts), sum(n // 16 for n in counts), sum(n % 16 for n in counts)


def extract(out, csv_dir):
    report = json.loads(gzip.decompress((out / 'results.json.gz').read_bytes()))
    raw = gzip.decompress((out / 'timing.txt.gz').read_bytes()).decode()
    samples, groups = [], {}
    for line in raw.splitlines():
        if not line.startswith('sample '): continue
        row = dict(part.split('=', 1) for part in line.split()[1:])
        for key in list(row):
            if key not in ['cohort', 'kind', 'style']: row[key] = int(row[key])
        assert row['sum'] == row['expected'] and row['observed'] == row['expected_observed']
        row['adjusted_cycles'] = row['cycles'] - row['cycles_base']
        row['adjusted_ticks'] = row['ticks'] - row['ticks_base']
        row['cycles_per_input'] = row['adjusted_cycles'] / row['iterations']
        row['ticks_per_input'] = row['adjusted_ticks'] / row['iterations']
        key = (row['cohort'], row['trial'])
        case = (row['kind'], row['style'])
        assert case not in groups.setdefault(key, {})
        groups[key][case] = row
        samples.append(row)
    assert len(samples) == report['record']['correct_batches'] == 2424
    assert report['guest_identity'] and report['timer_lines']
    rows, pairs = [], []
    for cohort in ['zero', 'remainder', 'groups', 'mixed']:
        rounds = [groups[(cohort, t)] for t in range(101)]
        assert all(len(round_) == 6 for round_ in rounds)
        for kind in ['bpf', 'native']:
            for style in ['inline', 'step', 'group']:
                values = [round_[(kind, style)] for round_ in rounds]
                row = dict(cohort=cohort, kind=kind, style=style, samples=101, iterations=values[0]['iterations'],
                           matched_batches=101, matched_final_fields=101)
                steps, group_calls, remainder_calls = source_counts(cohort, row['iterations'])
                row.update(source_steps_per_batch=steps,
                           source_group_calls_per_batch=group_calls if style == 'group' else 0,
                           source_step_calls_per_batch=steps if style == 'step' else remainder_calls if style == 'group' else 0)
                row.update({'cycles_' + key: value for key, value in stats([v['cycles_per_input'] for v in values]).items()})
                row.update({'ticks_' + key: value for key, value in stats([v['ticks_per_input'] for v in values]).items()})
                row['perf_multiplexed_samples'] = sum(v['running'] != v['enabled'] for v in values)
                if kind == 'bpf':
                    meta = report['jit'][style]; stat = report['verification'][style]['statistics'][-1]
                    row.update(translated_slots=meta['translated_slots'], jit_bytes=meta['jit_bytes'],
                               processed_insns=stat['processed'], processed_limit=stat['limit'],
                               total_states=stat['total_states'], peak_states=stat['peak_states'])
                else:
                    row.update(translated_slots='', jit_bytes='', processed_insns='', processed_limit='', total_states='', peak_states='')
                rows.append(row)
            for first, second in [('step', 'inline'), ('group', 'inline'), ('step', 'group')]:
                values = [r[(kind, first)]['cycles_per_input'] - r[(kind, second)]['cycles_per_input'] for r in rounds]
                pairs.append(dict(cohort=cohort, kind=kind, first=first, second=second,
                                  positive_pairs=sum(value > 0 for value in values), **stats(values)))
        for style in ['inline', 'step', 'group']:
            values = [r[('bpf', style)]['cycles_per_input'] - r[('native', style)]['cycles_per_input'] for r in rounds]
            pairs.append(dict(cohort=cohort, kind='bpf_minus_native', first=style, second=style,
                              positive_pairs=sum(value > 0 for value in values), **stats(values)))
    result = dict(guest=report['guest_identity'], timers=report['timer_lines'], checked_batches=len(samples),
                  timings=rows, paired_differences=pairs)
    (out / 'audit.json.gz').write_bytes(gzip.compress(json.dumps(result, indent=2).encode(), compresslevel=6))
    if csv_dir:
        for name, values in [('samples.csv', samples), ('results.csv', rows), ('paired.csv', pairs)]:
            with (csv_dir / name).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(values[0]), lineterminator='\n')
                writer.writeheader(); writer.writerows(values)
            assert (csv_dir / name).stat().st_size <= 1024*1024
            print(name, len(values), 'rows', (csv_dir / name).stat().st_size, 'bytes')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    extract(args.out, args.csv_dir)
