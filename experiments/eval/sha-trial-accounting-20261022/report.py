#!/usr/bin/env python3
"""Keep complete-trial costs separate from standalone deployment comparisons."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))


def report(run, dest=None):
    run = Path(run).absolute()
    dest = Path(dest or HERE)
    dest.mkdir(parents=True, exist_ok=True)
    source = run / 'inputs'
    plan = record(source / 'plan.json.gz')
    preparation = record(source / 'preparation.json.gz')
    exit_receipt = record(source / 'supervisor-exit.json.gz')
    costs = [record(source / f'costs-{copy}.json.gz') for copy in [1, 2]]
    rows = []

    def add(kind, **values):
        rows.append(dict(kind=kind, **values))

    guest_total = 0
    for copy, cost in enumerate(costs, 1):
        for mode in ['control', 'agent', 'native']:
            value = cost[mode + '_guest_ns']
            guest_total += value
            add('guest_interval', copy=copy, mode=mode, value_ns=value,
                credited_future_jobs=4096 if mode == 'agent' else 0,
                diagnostic_production_jobs=0 if mode == 'agent' else 4096,
                method='actual full host interval, including boot/checks/transport/teardown')
    shared = preparation['shared_ns']
    extra = preparation['agent_extra_ns']
    trial = exit_receipt['elapsed_ns']
    remainder = trial - shared - extra - guest_total
    assert remainder >= 0
    control = sum(cost['control_guest_ns'] for cost in costs)
    native = sum(cost['native_guest_ns'] for cost in costs)
    agent = sum(cost['agent_guest_ns'] for cost in costs)
    reference = shared + control
    agent_subtotal = shared + extra + agent + remainder
    diagnostic = control + native
    history = plan['partial_history_ns']
    metrics = dict(shared_preparation_ns=shared, agent_extra_preparation_ns=extra,
                   complete_guest_intervals_ns=guest_total, observer_remainder_ns=remainder,
                   complete_evaluation_ns=trial, two_unchanged_futures_reference_ns=reference,
                   agent_interval_subtotal_ns=agent_subtotal, diagnostic_guest_intervals_ns=diagnostic,
                   reference_minus_agent_subtotal_ns=reference-agent_subtotal,
                   reference_minus_complete_evaluation_ns=reference-trial,
                   recorded_prior_prefix_ns=history,
                   reference_minus_evaluation_and_prefix_ns=reference-trial-history)
    for metric, value in metrics.items():
        add('accounting', metric=metric, value_ns=value)
    for row in table(source / 'report.csv.gz'):
        if row['kind'] == 'mode_cost':
            add('standalone_comparison', copy=int(row['copy']),
                value_ns=int(row['unchanged_minus_agent_ns']),
                method='unchanged source result; one shared preparation and full observer remainder per standalone comparison')
    observed = record(source / 'independent-controls.json.gz')
    counts = dict(source_KVM_guests=observed['actual_KVM_attempts'], source_retained_proposals=observed['retained_proposals'],
                  source_checked_digests=observed['checked_digests'], credited_future_jobs=8192,
                  diagnostic_production_jobs=16384, new_KVM_boots=0, new_agent_decisions=0,
                  new_savings_credit_ns=0, raw_snapshot_files=len(record(run / 'plan.json.gz')['input_names']))
    for metric, value in counts.items():
        add('count', metric=metric, value=value)
    fields = ['kind', 'copy', 'mode', 'metric', 'value_ns', 'value', 'credited_future_jobs',
              'diagnostic_production_jobs', 'method']
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    payload = stream.getvalue().encode()
    assert len(payload) <= 1_000_000
    local = [int(row['value_ns']) for row in rows if row['kind'] == 'standalone_comparison']
    paragraph = (
        f'The completed six-guest SHA evaluation costs {trial/1e9:.3f} s, versus {reference/1e9:.3f} s '
        f'for its two recorded unchanged futures plus one shared preparation: '
        f'{(reference-trial)/1e9:+.3f} s trial balance when only the 8,192 selected-future jobs receive workload credit. '
        f'The 16,384 control/native production jobs are diagnostics; qualification remains charged inside agent intervals. '
        f'Adding the retained {history/1e9:.3f} s prior execution prefix once gives {(reference-trial-history)/1e9:+.3f} s. '
        f'The earlier standalone savings remain {min(local)/1e9:.3f}–{max(local)/1e9:.3f} s per 4,096-job comparison. '
        f'This changes the accounting boundary, not the decisions or prices. All durations use recorded host clocks; '
        f'guest task-clock is not subtracted. The agent-only interval subtotal removes sequential diagnostics '
        f'retrospectively; a two-guest-only deployment was not rerun. Earlier authoring and later reporting/audits/billing '
        f'remain unpriced, so full lifetime net remains unmeasured. Zero new KVM runs, decisions or savings credit. '
        f'[CSV](results.csv); source `results/{Path(record(run / "plan.json.gz")["source_run"]).name}/`; '
        f'raw `results/{run.name}/`.\n'
    )
    (dest / 'analysis.md').write_text(paragraph)
    (dest / 'results.csv').write_bytes(payload)
    (run / 'analysis.md.gz').write_bytes(gzip.compress(paragraph.encode()))
    (run / 'report.csv.gz').write_bytes(gzip.compress(payload))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--report-dir', type=Path)
    args = parser.parse_args()
    report(args.run, args.report_dir)
