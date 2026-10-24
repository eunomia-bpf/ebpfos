#!/usr/bin/env python3
"""Independently check every signed prefix and crossing from retained batches."""
import argparse, csv, gzip, json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    return list(csv.DictReader(gzip.open(path, 'rt')))


def audit(raw, report):
    plan = record(raw/'plan.json.gz')
    with report.open() as stream:
        rows = list(csv.DictReader(stream))
    prefixes = {(r['cohort'], int(r['copy']), int(r['selected_jobs'])): r for r in rows if r['kind'] == 'observed_prefix'}
    summaries = {(r['cohort'], int(r['copy']), r['metric']): r['value'] for r in rows if r['kind'] == 'episode'}
    snapshots = numeric = flags = total = 0
    guests = outputs = boundaries = full_repaid = 0
    for source in plan['sources']:
        cohort, origin = source['cohort'], Path(source['source_run'])
        child = origin/source['child']
        for name in source['snapshots']:
            if name.startswith('copy-'):
                part, filename = name.split('/')
                copy = int(part.split('-')[1])
                target = child/f'uniform-large-{copy}'/filename if filename in ['costs.json.gz', 'decision.csv.gz'] else child/f'uniform-large-{filename.split(".")[0]}-{copy}/batches.csv.gz'
            else:
                target = child/'plan.json.gz' if name == 'source-plan.json.gz' else origin/name
            assert gzip.decompress((raw/cohort/name).read_bytes()) == gzip.decompress(target.read_bytes()), name
            snapshots += 1
        state = record(raw/cohort/'state.json.gz')
        counts = {r['metric']: int(r['value']) for r in table(raw/cohort/'report.csv.gz') if r['kind'] == 'proposal_count'}
        guests += state['KVM_boots']
        outputs += counts['checked_Git_jobs']
        boundaries += counts['CRC_boundaries']
        for copy in [1, 2]:
            episode = raw/cohort/f'copy-{copy}'
            costs = record(episode/'costs.json.gz')
            future = table(episode/'future.csv.gz')
            n = source['future_jobs']//8
            original = [int(r['batch_ns']) for r in sorted(future, key=lambda x: int(x['block'])) if r['role'] == 'reference']
            selected = [int(r['batch_ns']) for r in sorted(future, key=lambda x: int(x['block'])) if r['role'] == 'selected']
            assert len(original) == len(selected) == n
            qual = costs['shared_preparation_ns']+costs['calibration_wall_ns']+costs['decision_wall_ns']
            rollout = costs['future_wall_ns']-sum(map(lambda x: int(x['batch_ns']), future))
            assert qual == costs['qualification_actual_ns'] and rollout >= 0
            paths = {k: [] for k in ['qualification_only_ns', 'full_rollout_charged_ns', 'observed_audit_charged_ns']}
            accumulated = 0
            # Accumulate audit timing by block separately from the report's pair dictionary.
            audits = sorted([(int(r['block']), int(r['batch_ns'])) for r in future if r['role'] in ['reference', 'oracle']])
            cursor = audit_ns = 0
            for index, (a, b) in enumerate(zip(original, selected)):
                accumulated += a-b
                while cursor < len(audits) and audits[cursor][0] <= index:
                    audit_ns += audits[cursor][1]
                    cursor += 1
                expected = dict(savings_ns=accumulated, qualification_only_ns=accumulated-qual,
                                full_rollout_charged_ns=accumulated-qual-rollout,
                                observed_audit_charged_ns=accumulated-qual-rollout-audit_ns)
                saved = prefixes[cohort, copy, 8*(index+1)]
                for key, value in expected.items():
                    assert int(saved[key]) == value, (cohort, copy, index, key)
                    numeric += 1
                    if key in paths:
                        paths[key].append(value)
                total += 1
            history = record(raw/cohort/'source-plan.json.gz')['historical_charge_ns']
            expected = dict(qualification_actual_ns=qual, full_rollout_overhead_ns=rollout,
                            historical_charge_ns=history, selected_future_jobs=8*n,
                            final_savings_ns=accumulated, final_full_rollout_charged_ns=accumulated-qual-rollout,
                            final_observed_audit_charged_ns=accumulated-qual-rollout-audit_ns,
                            final_history_charged_ns=accumulated-qual-rollout-audit_ns-history)
            for key, path in paths.items():
                positive = [i for i, value in enumerate(path) if value >= 0]
                negative = [i for i, value in enumerate(path) if value < 0]
                first = 8*(min(positive)+1) if positive else ''
                persistent = 8*(max(negative)+2) if negative and max(negative) < n-1 else 8 if not negative else ''
                expected[key+'_first_repaid_jobs'] = first
                expected[key+'_sustained_repaid_jobs'] = persistent
                expected[key+'_negative_prefixes_after_first'] = len([i for i in negative if positive and i > min(positive)])
                if key == 'full_rollout_charged_ns':
                    full_repaid += bool(positive)
                if key == 'observed_audit_charged_ns':
                    assert not positive
                    flags += 1
            for key, value in expected.items():
                assert summaries[cohort, copy, key] == str(value), (cohort, copy, key)
                numeric += 1
    counts = {r['metric']: int(r['value']) for r in rows if r['kind'] == 'count'}
    expected = dict(source_cohorts=2, source_episodes=4, source_KVM_guests=guests,
                    source_checked_Git_jobs=outputs, source_CRC_boundaries=boundaries,
                    observed_batch_pairs=total, selected_future_jobs=8*total,
                    full_rollout_repaid_episodes=full_repaid, audit_repaid_episodes=0,
                    history_repaid_episodes=0, new_KVM_boots=0, new_agent_credit_ns=0)
    assert counts == expected and len(prefixes) == total and len(summaries) == 4*17
    proof = dict(independent_numeric_fields=numeric, audit_no_repayment_flags=flags,
                 source_snapshot_payloads_equal=snapshots, **expected)
    (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()))
    (raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('raw', type=Path)
    parser.add_argument('--report', type=Path, default=HERE/'results.csv')
    args = parser.parse_args()
    audit(args.raw.absolute(), args.report)
