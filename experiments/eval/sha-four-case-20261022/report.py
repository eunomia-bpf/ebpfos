#!/usr/bin/env python3
"""Report eight observed decisions and charge each source observer interval once."""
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
    return list(csv.DictReader(gzip.open(path, 'rt')))


def report(run, dest=None):
    run = Path(run).absolute()
    dest = Path(dest or HERE)
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    complete = setup_cost = reference = kept = positive = source_guests = setup_guests = digests = setup_digests = selected = proposals = setup_jobs = 0
    ratios = []
    speed_passes = cost_passes = 0
    kept_balances, rejected_balances = [], []
    plan = record(run / 'plan.json.gz')
    for source in plan['source_runs']:
        label = source['case']
        p = run / 'inputs' / label
        original = record(p / 'plan.json.gz')
        prep = record(p / 'preparation.json.gz')
        proof = record(p / 'independent-controls.json.gz')
        source_rows = table(p / 'report.csv.gz')
        horizon = original['future_jobs']
        size = original.get('input_bytes', 64 << 20)
        clock = record(p / 'supervisor-exit.json.gz')['elapsed_ns']
        ref = prep['shared_ns'] + sum(record(p / f'copy-{copy}-control-elapsed.json.gz')['ns'] for copy in [1, 2])
        complete += clock
        reference += ref
        source_guests += record(p / 'state.json.gz')['KVM_boots']
        digests += proof['checked_digests']
        selected += 2 * horizon
        for copy in [1, 2]:
            decision = {k: int(v) for k, v in table(p / f'copy-{copy}-agent__decision.csv.gz')[0].items()}
            mode = next(row for row in source_rows if row['kind'] == 'mode_cost' and row['copy'] == str(copy))
            native = next(row for row in source_rows if row['kind'] == 'native_comparison' and row['copy'] == str(copy))
            balance = int(mode['unchanged_minus_agent_ns'])
            keep = decision['keep_local']
            gain = max(min(decision['original_ns'], decision['unchanged_ns']) - decision['proposal_ns'], 0)
            minimum_jobs = (decision['local_fee_ns'] + gain - 1) // gain if gain else -1
            cost_pass = int(decision['credit_ns'] >= decision['local_fee_ns'])
            speed_passes += decision['performance']
            cost_passes += cost_pass
            kept += keep
            positive += balance > 0
            proposals += horizon * keep
            (kept_balances if keep else rejected_balances).append(balance)
            ratios.append(float(mode['agent_over_native']))
            rows.append(dict(kind='decision', case=label, copy=copy, input_bytes=size, future_jobs=horizon,
                keep=keep, performance=decision['performance'], original_wins=decision['original_wins'], unchanged_wins=decision['unchanged_wins'],
                projected_credit_ns=decision['credit_ns'], local_fee_ns=decision['local_fee_ns'],
                projected_credit_minus_fee_ns=decision['credit_ns'] - decision['local_fee_ns'], forecast_minimum_jobs=minimum_jobs, cost_pass=cost_pass,
                control_ns=int(mode['control_ns']), agent_ns=int(mode['agent_ns']), native_ns=int(mode['native_ns']),
                unchanged_minus_agent_ns=balance, agent_over_native=float(mode['agent_over_native']),
                production_CPU_ratio=float(native['task_clock_ratio']), production_wall_ratio=float(native['wall_ratio']),
                published_owners=8 * keep, proposal_production_jobs=horizon * keep,
                scope='standalone mode cost includes full source observer remainder; shared preparation once per comparison; distinct cases/copies, not additive series profit'))
        rows.append(dict(kind='trial', case=label, completed_ns=clock, unchanged_reference_ns=ref,
                         reference_minus_evaluation_ns=ref - clock, prior_execution_ns=original['partial_history_ns'],
                         scope='two observed unchanged futures plus shared preparation once; all six source guests charged; prior history overlaps other rows'))
        if source['setup']:
            setup = p / 'setup'
            elapsed = record(setup / 'supervisor-exit.json.gz')['elapsed_ns']
            counts = record(setup / 'counts.json.gz')
            guests = record(setup / 'state.json.gz')['KVM_boots']
            setup_cost += elapsed
            setup_guests += guests
            setup_digests += counts['checked_digests']
            setup_jobs += counts['production_jobs']
            rows.append(dict(kind='setup_attempt', case=label, elapsed_ns=elapsed, KVM_attempts=guests,
                             checked_digests=counts['checked_digests'], diagnostic_production_jobs=counts['production_jobs'],
                             scope='failed trial, retained completed guest work is diagnostic; no new decision or future credit'))
    foundation = record(run / 'inputs/large/plan.json.gz')['partial_history_ns']
    series = complete + setup_cost
    counts = dict(source_decisions=2 * len(plan['source_runs']), source_speed_passes=speed_passes, source_cost_passes=cost_passes, retained_proposals=kept, positive_standalone_comparisons=positive,
                  published_exercised_owners=8 * kept, proposal_production_jobs=proposals, selected_future_jobs=selected,
                  completed_trial_production_jobs=3 * selected, diagnostic_production_jobs=2 * selected + setup_jobs,
                  completed_trial_checked_digests=digests, setup_checked_digests=setup_digests,
                  actual_source_KVM_attempts=source_guests + setup_guests, completed_trial_guests=source_guests,
                  setup_attempt_guests=setup_guests, new_KVM_boots=0, new_agent_decisions=0, new_savings_credit_ns=0)
    for metric, value in counts.items():
        rows.append(dict(kind='count', metric=metric, value=value))
    accounting = dict(completed_trials_ns=complete, setup_attempts_ns=setup_cost, series_evaluation_ns=series,
        unchanged_futures_reference_ns=reference, reference_minus_series_ns=reference - series,
        recorded_pre_series_ns=foundation, reference_minus_series_and_prior_ns=reference - series - foundation)
    for metric, value in accounting.items():
        rows.append(dict(kind='accounting', metric=metric, value=value,
                         scope='host observer intervals counted once; nested prior-history fields are not summed; later reporting/authoring and gaps unpriced'))
    fields = list(dict.fromkeys(key for row in rows for key in row))
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    payload = stream.getvalue().encode()
    assert len(payload) <= 1_000_000
    def comparison_text(label, values):
        if not values:
            return 'no ' + label
        low, high = min(values) / 1e9, max(values) / 1e9
        if low > 0:
            return f'{label} save {low:.3f}–{high:.3f}s'
        if high < 0:
            return f'{label} cost {-high:.3f}–{-low:.3f}s more than unchanged'
        return f'{label} have unchanged-minus-agent balances {low:+.3f} to {high:+.3f}s'
    kept_text = comparison_text('kept copies', kept_balances)
    rejected_text = comparison_text('rejected copies', rejected_balances)
    paragraph = (f'Four retained live-SHA cases yield {kept}/8 keeps and {positive}/8 positive standalone comparisons: {kept_text}; {rejected_text}. '
        f'{speed_passes}/8 pass the speed rule and {cost_passes}/8 cover the forecast fee; CSV minimum-job thresholds are arithmetic forecasts, not observed payback. '
        f'Cases are 64 MiB/4,096 jobs and 1 MiB/4,096, 32,768 or 65,536 jobs, each with two sequential eight-caller/eight-vCPU copies. Native mode-cost ratios span {min(ratios):.3f}–{max(ratios):.3f}x; prices are not pooled. '
        f'All {source_guests + setup_guests} source KVM attempts are charged once: observed series cost {series/1e9:.3f}s versus {reference/1e9:.3f}s for eight unchanged futures plus preparation once per trial, a {(reference-series)/1e9:+.3f}s balance. '
        f'Counting the recorded pre-series prefix once gives {(reference-series-foundation)/1e9:+.3f}s. The {source_guests} completed-trial guests check {digests:,} digests/receipts; {proposals:,} proposal jobs and {8*kept} original-owner publications were observed. '
        'Retained candidates/hot inputs, shared host; later reporting/authoring unpriced, lifetime net unknown. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. Zero new KVM runs, decisions or credit. '
        f'[CSV](results.csv); raw `results/{run.name}/`.\n')
    (dest / 'results.csv').write_bytes(payload)
    (dest / 'analysis.md').write_text(paragraph)
    (run / 'report.csv.gz').write_bytes(gzip.compress(payload))
    (run / 'analysis.md.gz').write_bytes(gzip.compress(paragraph.encode()))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--report-dir', type=Path)
    args = parser.parse_args()
    report(args.run, args.report_dir)
