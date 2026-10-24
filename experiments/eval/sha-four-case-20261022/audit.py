#!/usr/bin/env python3
"""Recompute the series from guest receipts, CPU sums and host observer clocks."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import tarfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode() if path.suffix == '.gz' else path.read_text())))


def audit(run, report_path=None):
    run = Path(run).absolute()
    assert record(run / 'state.json.gz')['complete']
    plan = record(run / 'plan.json.gz')
    assert [s['case'] for s in plan['source_runs']] == ['large', 'small', 'reuse', 'mid']
    expected = {}
    complete = setup_cost = reference = kept = positive = source_guests = setup_guests = digests = setup_digests = selected = proposals = setup_jobs = snapshots = 0
    foundation = record(run / 'inputs/large/plan.json.gz')['partial_history_ns']
    prefix = foundation
    requests = groups_checked = 0
    speed_passes = cost_passes = 0

    def expect(key, **values):
        assert key not in expected
        expected[key] = values

    for source in plan['source_runs']:
        label = source['case']
        p = run / 'inputs' / label
        original = Path(source['path'])
        for path in p.iterdir():
            if path.is_file():
                assert path.read_bytes() == (original / path.name.replace('__', '/')).read_bytes()
                snapshots += 1
        original_plan = record(p / 'plan.json.gz')
        prep = record(p / 'preparation.json.gz')
        proof = record(p / 'independent-controls.json.gz')
        state = record(p / 'state.json.gz')
        receipt = record(p / 'supervisor-exit.json.gz')
        assert state['complete'] and state['KVM_boots'] == 6 and receipt['returncode'] == 0 and proof['postprocessing_charged']
        horizon = original_plan['future_jobs']
        size = original_plan.get('input_bytes', 64 << 20)
        assert (size, horizon) == {'large': (64 << 20, 4096), 'small': (1 << 20, 4096), 'reuse': (1 << 20, 65536), 'mid': (1 << 20, 32768)}[label]
        if source['setup']:
            setup = p / 'setup'
            old = Path(source['setup'])
            for name in ['state.json.gz', 'supervisor-exit.json.gz']:
                assert (setup / name).read_bytes() == (old / name).read_bytes()
                snapshots += 1
            earlier = record(setup / 'supervisor-exit.json.gz')
            old_state = record(setup / 'state.json.gz')
            assert earlier['returncode'] != 0 and not old_state['complete']
            count = jobs = 0
            old_fixtures = record(old / 'fixtures.json.gz')
            for path in old.glob('copy-*/jobs.csv.gz'):
                for row in table(path):
                    count += 1
                    jobs += row['stage'] == 'production'
                    assert row['failures'] == '0'
                    assert row['digest'] == old_fixtures[row['size']]
            assert record(setup / 'counts.json.gz') == dict(checked_digests=count, production_jobs=jobs)
            setup_cost += earlier['elapsed_ns']
            prefix += earlier['elapsed_ns']
            setup_guests += old_state['KVM_boots']
            setup_digests += count
            setup_jobs += jobs
            expect(('setup_attempt', label), elapsed_ns=earlier['elapsed_ns'], KVM_attempts=old_state['KVM_boots'], checked_digests=count, diagnostic_production_jobs=jobs)
        assert original_plan['partial_history_ns'] == prefix
        prefix += receipt['elapsed_ns']
        complete += receipt['elapsed_ns']
        source_guests += state['KVM_boots']
        selected += 2 * horizon
        guest_costs = {(copy, mode): record(p / f'copy-{copy}-{mode}-elapsed.json.gz')['ns'] for copy in [1, 2] for mode in ['control', 'agent', 'native']}
        remainder = receipt['elapsed_ns'] - prep['shared_ns'] - prep['agent_extra_ns'] - sum(guest_costs.values())
        assert remainder >= 0
        ref = prep['shared_ns'] + sum(guest_costs[copy, 'control'] for copy in [1, 2])
        reference += ref
        expect(('trial', label), completed_ns=receipt['elapsed_ns'], unchanged_reference_ns=ref,
               reference_minus_evaluation_ns=ref - receipt['elapsed_ns'], prior_execution_ns=original_plan['partial_history_ns'])
        fixtures = record(p / 'fixtures.json.gz')
        pattern = bytes((i * 29 + 7) & 255 for i in range(256)) * 4096
        for raw_size, expected_digest in fixtures.items():
            digest = hashlib.sha256()
            left = int(raw_size)
            while left:
                data = pattern[:min(left, len(pattern))]
                digest.update(data)
                left -= len(data)
            assert digest.hexdigest() == expected_digest
        case_digests = case_groups = 0
        for copy in [1, 2]:
            d = {k: int(v) for k, v in table(p / f'copy-{copy}-agent__decision.csv.gz')[0].items()}
            dc = {k: int(v) for k, v in table(p / f'copy-{copy}-agent__decision-cost.csv.gz')[0].items()}
            windows = defaultdict(dict)
            for row in table(original / f'copy-{copy}-agent/batches.csv.gz'):
                if row['stage'] == 'calibration':
                    arm, block = int(row['owner_arm']), int(row['block'])
                    assert block not in windows[arm]
                    windows[arm][block] = int(row['batch_ns']) // 8
            assert all(set(windows[a]) == set(range(32)) for a in range(3))
            median = [sorted(windows[a].values())[16] for a in range(3)]
            wins = [sum(windows[2][b] * 100 <= windows[a][b] * 95 for b in range(32)) for a in [0, 1]]
            performance = int(median[2] * 100 <= min(median[:2]) * 95 and min(wins) >= 24)
            credit = max(min(median[:2]) - median[2], 0) * horizon
            fee = dc['prefix_ns'] + dc['qualification_ns'] + d['selection_ns'] + original_plan['rollout_allowance_ns']
            keep = int(performance and credit >= fee)
            gain = max(min(median[:2]) - median[2], 0)
            minimum_jobs = (fee + gain - 1) // gain if gain else -1
            cost_pass = int(credit >= fee)
            speed_passes += performance
            cost_passes += cost_pass
            assert d['keep_local'] == keep and d['performance'] == performance and d['credit_ns'] == credit and d['local_fee_ns'] == fee
            prices = {}
            for mode in ['control', 'agent', 'native']:
                guest = original / f'copy-{copy}-{mode}'
                groups = defaultdict(lambda: [0, 0, 0])
                assert gzip.decompress((guest / 'control.rc.gz').read_bytes()).strip() == b'0'
                for row in table(guest / 'jobs.csv.gz'):
                    n = int(row['size'])
                    version = 3 if mode == 'native' else 1 if row['stage'] == 'before' else 2 if mode == 'control' else (3 if keep else 1) if row['stage'] == 'production' else int(row['owner_arm']) + 1
                    chunk = 128 if version == 3 else 16
                    assert int(row['version']) == version and row['digest'] == fixtures[str(n)] and row['failures'] == '0'
                    calls = (n // 64 + chunk - 1) // chunk + 3
                    assert int(row['commands']) == calls and int(row['compiled']) == int(mode != 'native')
                    if row['stage'] == 'production':
                        assert n == size and 0 <= int(row['block']) < horizon // 8
                    key = tuple(row[k] for k in ['stage', 'size', 'owner_arm', 'block', 'ordinal'])
                    group = groups[key]
                    group[0] += 1
                    group[1] += int(row['task_clock_ns'])
                    group[2] |= 1 << int(row['worker'])
                    case_digests += 1
                    requests += calls * (mode != 'native')
                production = []
                for row in table(guest / 'batches.csv.gz'):
                    key = tuple(row[k] for k in ['stage', 'size', 'owner_arm', 'block', 'ordinal'])
                    assert groups.pop(key) == [8, int(row['task_clock_ns']), 255]
                    case_groups += 1
                    if row['stage'] == 'production':
                        production.append(row)
                assert not groups and len(production) == horizon // 8
                prices[mode] = (sum(int(x['task_clock_ns']) for x in production), sum(int(x['batch_ns']) for x in production))
            live = table(original / f'copy-{copy}-agent/live-publication.csv.gz')
            assert len(live) == 8 and {int(x['worker']) for x in live} == set(range(8))
            for row in live:
                assert int(row['keep']) == keep and row['map_before'] == row['map_after'] and row['calls_before'] == row['calls_after'] and int(row['calls_before']) > 0 and row['state_equal'] == '1'
            control = prep['shared_ns'] + guest_costs[copy, 'control']
            agent = prep['shared_ns'] + prep['agent_extra_ns'] + guest_costs[copy, 'agent'] + remainder
            native = prep['shared_ns'] + guest_costs[copy, 'native']
            balance = control - agent
            kept += keep
            positive += balance > 0
            proposals += horizon * keep
            expect(('decision', label, copy), input_bytes=size, future_jobs=horizon, keep=keep, performance=performance,
                   original_wins=wins[0], unchanged_wins=wins[1], projected_credit_ns=credit, local_fee_ns=fee,
                   projected_credit_minus_fee_ns=credit - fee, forecast_minimum_jobs=minimum_jobs, cost_pass=cost_pass,
                   control_ns=control, agent_ns=agent, native_ns=native, unchanged_minus_agent_ns=balance,
                   agent_over_native=Fraction(agent, native), production_CPU_ratio=Fraction(prices['agent'][0], prices['native'][0]),
                   production_wall_ratio=Fraction(prices['agent'][1], prices['native'][1]), published_owners=8 * keep, proposal_production_jobs=horizon * keep)
        assert case_digests == proof['checked_digests'] and case_groups == proof['child_counter_sum_groups']
        digests += case_digests
        groups_checked += case_groups
    assert prefix == foundation + complete + setup_cost
    counts = dict(source_decisions=2 * len(plan['source_runs']), source_speed_passes=speed_passes, source_cost_passes=cost_passes, retained_proposals=kept, positive_standalone_comparisons=positive,
                  published_exercised_owners=8 * kept, proposal_production_jobs=proposals, selected_future_jobs=selected,
                  completed_trial_production_jobs=3 * selected, diagnostic_production_jobs=2 * selected + setup_jobs,
                  completed_trial_checked_digests=digests, setup_checked_digests=setup_digests,
                  actual_source_KVM_attempts=source_guests + setup_guests, completed_trial_guests=source_guests,
                  setup_attempt_guests=setup_guests, new_KVM_boots=0, new_agent_decisions=0, new_savings_credit_ns=0)
    for metric, value in counts.items():
        expect(('count', metric), value=value)
    series = complete + setup_cost
    for metric, value in dict(completed_trials_ns=complete, setup_attempts_ns=setup_cost, series_evaluation_ns=series,
            unchanged_futures_reference_ns=reference, reference_minus_series_ns=reference - series,
            recorded_pre_series_ns=foundation, reference_minus_series_and_prior_ns=reference - series - foundation).items():
        expect(('accounting', metric), value=value)
    seen = set()
    numeric = 0
    for row in table(Path(report_path) if report_path else run / 'report.csv.gz'):
        kind = row['kind']
        key = (kind, row['case'], int(row['copy'])) if kind == 'decision' else (kind, row['case']) if kind in ['trial', 'setup_attempt'] else (kind, row['metric'])
        assert key not in seen and key in expected
        seen.add(key)
        for field, value in expected[key].items():
            numeric += 1
            if isinstance(value, int):
                assert int(row[field]) == value, (key, field)
            else:
                assert math.isclose(float(row[field]), float(value), rel_tol=2e-12, abs_tol=1e-6), (key, field)
    assert seen == set(expected)
    members = 0
    with tarfile.open(run / 'inputs.tar.gz', 'r|gz') as archive:
        for entry in archive:
            if entry.isfile():
                assert (run / entry.name).read_bytes() == archive.extractfile(entry).read()
                members += 1
    proof = dict(**counts, series_evaluation_ns=series, reference_ns=reference, series_balance_ns=reference - series,
                 pre_series_execution_ns=foundation, balance_after_recorded_prefix_ns=reference - series - foundation,
                 nested_history_charged_once=True, standalone_balances_not_summed=True, source_snapshots_byte_equal=snapshots,
                 closed_archive_files_equal=members, closed_archives=1, independent_numeric_fields=numeric,
                 completed_trial_CPU_sum_groups=groups_checked, completed_trial_compiled_provider_requests=requests)
    (run / 'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()))
    print(json.dumps(proof))
    return proof


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    audit(args.run, args.report)
