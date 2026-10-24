#!/usr/bin/env python3
"""Check host intervals, accounting boundaries and unchanged source comparisons."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import tarfile


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    text = gzip.decompress(path.read_bytes()).decode() if path.suffix == '.gz' else path.read_text()
    return list(csv.DictReader(io.StringIO(text)))


def audit(run, report_path=None):
    run = Path(run).absolute()
    plan = record(run / 'plan.json.gz')
    source = Path(plan['source_run'])
    inputs = run / 'inputs'
    for name in plan['input_names']:
        assert (source / name).read_bytes() == (inputs / name).read_bytes(), name
    supervisor = record(inputs / 'supervisor-exit.json.gz')
    state = record(inputs / 'state.json.gz')
    assert supervisor['returncode'] == 0 and state['complete'] and state['KVM_boots'] == 6
    preparation = record(inputs / 'preparation.json.gz')
    source_plan = record(inputs / 'plan.json.gz')
    assert source_plan['future_jobs'] == 4096 and source_plan['copies'] == 2
    assert source_plan['concurrent_guests'] == 1
    elapsed = {}
    for copy in [1, 2]:
        costs = record(inputs / f'costs-{copy}.json.gz')
        for mode in ['control', 'agent', 'native']:
            receipt = inputs / f'copy-{copy}-{mode}-elapsed.json.gz'
            value = record(receipt)['ns']
            assert value > 0 and value == costs[mode + '_guest_ns']
            assert gzip.decompress((inputs / f'copy-{copy}-{mode}/control.rc.gz').read_bytes()).strip() == b'0'
            elapsed[copy, mode] = value
        decision = table(inputs / f'copy-{copy}-agent/decision.csv.gz')[0]
        assert int(decision['keep_local']) == costs['keep']
        assert costs['control_total_ns'] == preparation['shared_ns'] + elapsed[copy, 'control']
        assert costs['native_total_ns'] == preparation['shared_ns'] + elapsed[copy, 'native']
        assert costs['agent_total_ns'] == preparation['shared_ns'] + preparation['agent_extra_ns'] + elapsed[copy, 'agent']
    total_guests = sum(elapsed.values())
    observer = supervisor['elapsed_ns'] - total_guests - preparation['shared_ns'] - preparation['agent_extra_ns']
    assert observer >= 0
    baseline = preparation['shared_ns'] + elapsed[1, 'control'] + elapsed[2, 'control']
    actual = supervisor['elapsed_ns']
    diagnostics = sum(elapsed[copy, mode] for copy in [1, 2] for mode in ['control', 'native'])
    agent_only = actual - diagnostics
    history = source_plan['partial_history_ns']
    expected = {
        'shared_preparation_ns': preparation['shared_ns'],
        'agent_extra_preparation_ns': preparation['agent_extra_ns'],
        'complete_guest_intervals_ns': total_guests,
        'observer_remainder_ns': observer,
        'complete_evaluation_ns': actual,
        'two_unchanged_futures_reference_ns': baseline,
        'agent_interval_subtotal_ns': agent_only,
        'diagnostic_guest_intervals_ns': diagnostics,
        'reference_minus_agent_subtotal_ns': baseline - agent_only,
        'reference_minus_complete_evaluation_ns': baseline - actual,
        'recorded_prior_prefix_ns': history,
        'reference_minus_evaluation_and_prefix_ns': baseline - actual - history,
    }
    original = table(inputs / 'report.csv.gz')
    local = {int(row['copy']): int(row['unchanged_minus_agent_ns'])
             for row in original if row['kind'] == 'mode_cost'}
    assert set(local) == {1, 2}
    for copy in [1, 2]:
        assert local[copy] == (elapsed[copy, 'control'] - elapsed[copy, 'agent']
                              - preparation['agent_extra_ns'] - observer)
    evidence = record(inputs / 'independent-controls.json.gz')
    credited_jobs = 2 * source_plan['future_jobs']
    assert evidence['production_jobs'] == 3 * credited_jobs
    counts = dict(source_KVM_guests=6, source_retained_proposals=sum(
        int(table(inputs / f'copy-{copy}-agent/decision.csv.gz')[0]['keep_local']) for copy in [1, 2]),
        source_checked_digests=evidence['checked_digests'], credited_future_jobs=credited_jobs,
        diagnostic_production_jobs=evidence['production_jobs']-credited_jobs,
        new_KVM_boots=0, new_agent_decisions=0, new_savings_credit_ns=0,
        raw_snapshot_files=len(plan['input_names']))
    rows = table(Path(report_path) if report_path else run / 'report.csv.gz')
    assert Counter(row['kind'] for row in rows) == Counter(guest_interval=6, accounting=12,
                                                        standalone_comparison=2, count=9)
    seen = set()
    numeric = 0
    for row in rows:
        kind = row['kind']
        if kind == 'accounting':
            key = kind, row['metric']
            assert int(row['value_ns']) == expected[row['metric']]
            numeric += 1
        elif kind == 'count':
            key = kind, row['metric']
            assert int(row['value']) == counts[row['metric']]
            numeric += 1
        elif kind == 'standalone_comparison':
            copy = int(row['copy'])
            key = kind, copy
            assert int(row['value_ns']) == local[copy]
            numeric += 1
        else:
            copy, mode = int(row['copy']), row['mode']
            key = kind, copy, mode
            assert int(row['value_ns']) == elapsed[copy, mode]
            assert int(row['credited_future_jobs']) == (4096 if mode == 'agent' else 0)
            assert int(row['diagnostic_production_jobs']) == (0 if mode == 'agent' else 4096)
            numeric += 3
        assert key not in seen
        seen.add(key)
    archived = 0
    with tarfile.open(run / 'inputs.tar.gz', 'r|gz') as archive:
        for member in archive:
            if not member.isfile():
                continue
            assert archive.extractfile(member).read() == (run / member.name).read_bytes()
            archived += 1
    assert archived == len(plan['input_names'])
    assert (baseline - agent_only) - diagnostics == baseline - actual
    assert plan['new_KVM_boots'] == plan['new_agent_decisions'] == plan['new_savings_credit_ns'] == 0
    proof = dict(source_KVM_guests=6, source_selected_future_jobs=credited_jobs,
                 source_diagnostic_production_jobs=counts['diagnostic_production_jobs'],
                 actual_trial_ns=actual, unchanged_reference_ns=baseline,
                 trial_balance_ns=baseline-actual,
                 trial_balance_after_recorded_prefix_ns=baseline-actual-history,
                 independent_numeric_fields=numeric, byte_equal_source_snapshots=archived,
                 closed_archives=1, standalone_comparisons_byte_values_unchanged=True,
                 new_KVM_boots=0, new_agent_decisions=0, new_savings_credit_ns=0,
                 guest_timers_not_used_in_host_accounting=True)
    (run / 'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()))
    print(json.dumps(proof))
    return proof


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    audit(args.run, args.report)
