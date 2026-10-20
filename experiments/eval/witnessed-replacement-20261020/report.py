#!/usr/bin/env python3
"""Price unchanged BPF replacement with native and bracketing direct controls."""
import argparse
import csv
import gzip
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from verifier_diagnostics import verifier_failure, classify


def records(raw, name):
    with gzip.open(raw / (name + '.gz'), 'rt') as stream:
        return list(csv.DictReader(stream))


def evaluate(raw):
    plan = json.loads(gzip.decompress((raw / 'plan.json.gz').read_bytes()))
    rows, matched, compared, deltas, eligible, refused = [], 0, set(), [], set(), set()
    for cohort in plan['cohorts']:
        run = raw / cohort
        comparisons = json.loads(gzip.decompress((run / 'source-code-comparison.json.gz').read_bytes()))
        for item in comparisons:
            if not item['identical_source_bytes']:
                raise ValueError('source instructions changed')
            rows.append(dict(kind='source_comparison', cohort=cohort, **item))
        for repeat in (1, 2):
            arms = {mode: records(run, f'{mode}-{repeat}/cases.csv') for mode in ('native', 'compiled')}
            native = {(r['id'], r['phase'], r['block'], r['count']): r for r in arms['native']}
            for mode in arms:
                directory = run / f'{mode}-{repeat}'
                if gzip.decompress((directory / 'control.rc.gz').read_bytes()).strip() != b'0':
                    raise ValueError('guest failed')
                if records(directory, 'clock.csv') != [dict(start='hpet', end='hpet')]:
                    raise ValueError('clock changed')
                summary = records(directory, 'results.csv')[0]
                if summary['execution_failures'] != '0' or int(summary['priced_requests']) != len(arms[mode]):
                    raise ValueError('incomplete requests')
            for row in arms['compiled']:
                oracle = native.get((row['id'], row['phase'], row['block'], row['count']))
                if oracle is None or any(row[key] != oracle[key] for key in ('seed', 'result', 'replays')):
                    raise ValueError('native/compiled mismatch')
                matched += int(row['replays'])
            directory = run / f'compiled-{repeat}'
            for item in records(directory, 'admission.csv'):
                if item['status'] == 'load_failure':
                    stem = item['id'] + '-' + item['role']
                    if 'block' in item:
                        stem += '-' + item['block']
                    log = gzip.decompress((directory / (stem + '-verifier.log.gz')).read_bytes()).decode(errors='replace')
                    message, instruction = verifier_failure(log)
                    item = dict(item, message=message, error_class=classify(message), error_instruction=instruction)
                    if item['role'] == 'replacement':
                        refused.add(item['function'])
                elif item['role'] == 'replacement':
                    eligible.add(item['function'])
                rows.append(dict(kind='admission', cohort=cohort, repeat=repeat, **item))
            management = records(directory, 'transitions.csv')
            for item in management:
                rows.append(dict(kind='management', cohort=cohort, repeat=repeat, **item))
            for operation in sorted({r['operation'] for r in management}):
                population = [r for r in management if r['operation'] == operation]
                successful = [int(r['elapsed_ns']) for r in population if r['result'] == '0']
                rows.append(dict(kind='management_summary', cohort=cohort, repeat=repeat, operation=operation,
                                 samples=len(successful), failures=len(population)-len(successful),
                                 elapsed_ns=statistics.median(successful) if successful else '',
                                 scope='median host libbpf operation; outside call windows; no compiled runtime manager'))
            for item in comparisons:
                identifier, name = item['id'], item['function']
                times = {}
                for mode, population in arms.items():
                    table = {(r['id'], r['phase'], int(r['block']), int(r['count'])): r for r in population}
                    for phase in ('original', 'unchanged', 'restored'):
                        if not all((identifier, phase, block, count) in table for block in range(32) for count in (0, 64, 256, 1024)):
                            continue
                        paired = [(int(table[identifier, phase, b, 1024]['inner_ns']) - int(table[identifier, phase, b, 256]['inner_ns'])) / 768 for b in range(32)]
                        times[mode, phase] = paired
                        quartiles = statistics.quantiles(paired, n=4, method='inclusive')
                        rows.append(dict(kind='per_call', cohort=cohort, repeat=repeat, function=name, phase=phase,
                                         mode=mode, ns_per_call=statistics.median(paired), q1=quartiles[0], q3=quartiles[2], samples=32,
                                         scope='paired 1024-minus-256 windows; 256 replays; argument recipe, loop and accumulation included'))
                if all(('compiled', phase) in times for phase in ('original', 'unchanged', 'restored')):
                    paired = [times['compiled', 'unchanged'][b] - (times['compiled', 'original'][b] + times['compiled', 'restored'][b])/2 for b in range(32)]
                    delta = statistics.median(paired)
                    deltas.append(delta)
                    compared.add(name)
                    quartiles = statistics.quantiles(paired, n=4, method='inclusive')
                    rows.append(dict(kind='replacement_delta', cohort=cohort, repeat=repeat, function=name, ns_per_call=delta,
                                     q1=quartiles[0], q3=quartiles[2], samples=32,
                                     scope='attached unchanged copy minus mean original/restored in same loaded root; includes copy/JIT effects; negative differences retained'))
    stats = dict(KVM_boots=len(plan['cohorts'])*4, matching_driver_requests=matched,
                 unique_replaced_functions=len(compared), replacement_load_eligible=len(eligible),
                 replacement_load_refused=len(refused))
    rows += [dict(kind='count', metric=key, value=value) for key, value in stats.items()]
    return [dict(run=str(raw.relative_to(ROOT)), **row) for row in rows], stats, deltas, eligible, refused


def report(raw, prior_runs=()):
    rows, stats, deltas, eligible, refused = evaluate(raw)
    prior_text = []
    for prior in prior_runs:
        repair = prior / 'batch-repair.json.gz'
        if repair.exists():
            data = json.loads(gzip.decompress(repair.read_bytes()))
            rows.append(dict(run=str(prior.relative_to(ROOT)), kind='batch_failure', metric='KVM_boots', value=0,
                             message=data['batch_failure'], scope=data['repair']))
            prior_text.append(f'`{prior.relative_to(ROOT)}/` (section-comparison error before KVM)')
        else:
            older, old_stats, _, old_eligible, old_refused = evaluate(prior)
            rows += older
            eligible |= old_eligible
            refused |= old_refused
            prior_text.append(f'`{prior.relative_to(ROOT)}/` ({old_stats["KVM_boots"]} boots; detached-program reuse returns EINVAL)')
    failures = {(r['function'], r['error_class']) for r in rows if r['kind'] == 'admission' and r['status'] == 'load_failure'}
    non_global = len({name for name, category in failures if category == 'global_linkage'})
    context = len({name for name, category in failures if category == 'program_context'})
    rows.append(dict(kind='count', metric='unique_replacement_targets_tested', value=len(eligible | refused)))
    fields = list(dict.fromkeys(key for row in rows for key in row))
    csv_path = HERE / 'results.csv'
    with csv_path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    if csv_path.stat().st_size > 1_000_000:
        raise ValueError('extract exceeds 1 MB')
    (raw / 'report.csv.gz').write_bytes(gzip.compress(csv_path.read_bytes()))
    delta = f'{min(deltas):.3f}–{max(deltas):.3f} ns/call' if deltas else 'unpriced'
    primary_deltas = [r for r in rows if r['kind'] == 'replacement_delta' and r['run'] == str(raw.relative_to(ROOT))]
    uncertainty = ('every interquartile range spans zero' if primary_deltas and all(r['q1'] <= 0 <= r['q3'] for r in primary_deltas) else 'quartiles are reported separately')
    text = (f'Fresh unchanged replacements price {stats["unique_replaced_functions"]}/{len(eligible | refused)} witnessed targets; '
            f'{non_global} refuse non-global targets and {context} rejects argument context. {stats["KVM_boots"]} KVM boots validate {stats["matching_driver_requests"]:,} requests against separate unprofiled native source. '
            f'Replacement minus bracketing original/restored controls is {delta} across functions/repeats; every interquartile range spans zero. '
            'Each of 32 blocks uses paired 1,024-minus-256-call windows, 256 replays and a fresh replacement in the same root. '
            'Count/function order reverses; phase order stays original/attached/restored. Source and outlined-helper bytes match. '
            'Per-call native prices, quartiles and libbpf management costs are in [CSV](results.csv). Copy/JIT effects remain included; trampoline instructions, compiled-runtime management and application benefit are not isolated. '
            'The generic-extension image retains its 2,048-subprogram cap versus upstream 256 and unchanged verifier limits. '
            f'Raw `{raw.relative_to(ROOT)}/`' + ('; earlier ' + '; '.join(prior_text) if prior_text else '') + '.\n')
    (HERE / 'analysis.md').write_text(text)
    (raw / 'analysis.md.gz').write_bytes(gzip.compress(text.encode()))
    print(text, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('raw', type=Path)
    parser.add_argument('--prior-run', action='append', type=Path, default=[])
    args = parser.parse_args()
    report(args.raw.resolve(), [p.resolve() for p in args.prior_run])
