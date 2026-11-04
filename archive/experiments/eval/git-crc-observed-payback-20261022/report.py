#!/usr/bin/env python3
"""Retrospective prefix savings with full, unprorated rollout costs."""
import argparse, csv, gzip, io, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    return list(csv.DictReader(gzip.open(path, 'rt')))


def crossing(values):
    first = next((8*(i+1) for i, value in enumerate(values) if value >= 0), '')
    last_negative = max((i for i, value in enumerate(values) if value < 0), default=-1)
    sustained = 8*(last_negative+2) if last_negative < len(values)-1 else ''
    recrosses = sum(value < 0 for value in values[first//8:]) if first != '' else 0
    return first, sustained, recrosses


def report(raw, destination=None):
    dest = destination or HERE
    dest.mkdir(parents=True, exist_ok=True)
    plan = record(raw/'plan.json.gz')
    rows, summaries = [], []
    counts = dict(source_cohorts=0, source_episodes=0, source_KVM_guests=0,
                  source_checked_Git_jobs=0, source_CRC_boundaries=0,
                  observed_batch_pairs=0, selected_future_jobs=0,
                  full_rollout_repaid_episodes=0, audit_repaid_episodes=0,
                  history_repaid_episodes=0, new_KVM_boots=0, new_agent_credit_ns=0)
    for source in plan['sources']:
        cohort, horizon = source['cohort'], source['future_jobs']
        base = raw/cohort
        state, source_plan = record(base/'state.json.gz'), record(base/'source-plan.json.gz')
        prior = table(base/'report.csv.gz')
        assert state['complete'] and source_plan['future_jobs'] == horizon
        evidence = {r['metric']: int(r['value']) for r in prior if r['kind'] == 'proposal_count'}
        counts['source_cohorts'] += 1
        counts['source_KVM_guests'] += state['KVM_boots']
        counts['source_checked_Git_jobs'] += evidence['checked_Git_jobs']
        counts['source_CRC_boundaries'] += evidence['CRC_boundaries']
        rows.append(dict(kind='source', cohort=cohort, source=source['source_run']))
        for copy in [1, 2]:
            episode = base/f'copy-{copy}'
            decision = table(episode/'decision.csv.gz')[0]
            costs = record(episode/'costs.json.gz')
            future = table(episode/'future.csv.gz')
            assert int(decision['keep_reuse']) == 1 and int(decision['future_jobs']) == horizon
            n = horizon//8
            pairs = {(r['role'], int(r['block'])): int(r['batch_ns']) for r in future if r['role'] in ['reference', 'selected']}
            assert len(pairs) == 2*n and len(future) == 2*n+2*((n+15)//16)
            assert set(pairs) == {(role, i) for role in ['reference', 'selected'] for i in range(n)}
            overhead = costs['future_wall_ns']-sum(int(r['batch_ns']) for r in future)
            qualification = sum(costs[k] for k in ['shared_preparation_ns', 'calibration_wall_ns', 'decision_wall_ns'])
            assert qualification == costs['qualification_actual_ns'] and overhead >= 0
            audit_at = {}
            for r in future:
                if r['role'] in ['reference', 'oracle']:
                    block = int(r['block'])
                    audit_at[block] = audit_at.get(block, 0)+int(r['batch_ns'])
            savings = audit = 0
            paths = dict(qualification_only_ns=[], full_rollout_charged_ns=[], observed_audit_charged_ns=[])
            for i in range(n):
                savings += pairs['reference', i]-pairs['selected', i]
                audit += audit_at.get(i, 0)
                values = dict(qualification_only_ns=savings-qualification,
                              full_rollout_charged_ns=savings-qualification-overhead,
                              observed_audit_charged_ns=savings-qualification-overhead-audit)
                for key, value in values.items():
                    paths[key].append(value)
                rows.append(dict(kind='observed_prefix', cohort=cohort, copy=copy,
                                 selected_jobs=8*(i+1), savings_ns=savings, **values))
            previous = next(r for r in prior if r['kind'] == 'qualification_decision' and r['copy'] == str(copy))
            assert int(previous['realized_savings_ns']) == savings
            assert int(previous['accounted_reuse_net_ns']) == paths['full_rollout_charged_ns'][-1]
            ledger = next(r for r in prior if r['kind'] == 'observed_audit_ledger' and r['copy'] == str(copy))
            assert int(ledger['balance_after_observed_audits_ns']) == paths['observed_audit_charged_ns'][-1]
            summary = dict(qualification_actual_ns=qualification, full_rollout_overhead_ns=overhead,
                           historical_charge_ns=source_plan['historical_charge_ns'],
                           selected_future_jobs=horizon, final_savings_ns=savings,
                           final_full_rollout_charged_ns=paths['full_rollout_charged_ns'][-1],
                           final_observed_audit_charged_ns=paths['observed_audit_charged_ns'][-1],
                           final_history_charged_ns=paths['observed_audit_charged_ns'][-1]-source_plan['historical_charge_ns'])
            for key, values in paths.items():
                first, sustained, recrosses = crossing(values)
                for suffix, value in [('first_repaid_jobs', first), ('sustained_repaid_jobs', sustained), ('negative_prefixes_after_first', recrosses)]:
                    summary[key+'_'+suffix] = value
            for key, value in summary.items():
                rows.append(dict(kind='episode', cohort=cohort, copy=copy, metric=key, value=value))
            summaries.append(dict(cohort=cohort, copy=copy, **summary))
            counts['source_episodes'] += 1
            counts['observed_batch_pairs'] += n
            counts['selected_future_jobs'] += horizon
            counts['full_rollout_repaid_episodes'] += summary['full_rollout_charged_ns_first_repaid_jobs'] != ''
            counts['audit_repaid_episodes'] += summary['observed_audit_charged_ns_first_repaid_jobs'] != ''
            counts['history_repaid_episodes'] += any(v-source_plan['historical_charge_ns'] >= 0 for v in paths['observed_audit_charged_ns'])
    rows.extend(dict(kind='count', metric=k, value=v) for k, v in counts.items())
    short = [r for r in summaries if r['cohort'] == '8192']
    long = [r for r in summaries if r['cohort'] == '16384']
    points = sorted(r['full_rollout_charged_ns_sustained_repaid_jobs'] for r in long)
    assert all(isinstance(v, int) for v in points) and all(r['full_rollout_charged_ns_first_repaid_jobs'] == '' for r in short)
    assert counts['audit_repaid_episodes'] == counts['history_repaid_episodes'] == 0
    location = raw.relative_to(ROOT) if raw.is_relative_to(ROOT) else raw
    text = f'In the two completed 16,384-job CRC reuse episodes, observed cumulative savings repay qualification plus the entire measured rollout overhead at {points[0]:,} and {points[1]:,} selected jobs, staying nonnegative through each remaining observed prefix; neither 8,192-job episode repays those costs. Every prefix is charged full rollout overhead without proration, so these are conservative retrospective balances, not measured prefix wall costs or predictions for a new horizon. CSV retains all {counts["observed_batch_pairs"]:,} chronological eight-job pairs, signed savings, qualification-only and audit-inclusive balances. No observed prefix pays reference/native audits or historical costs. Same retained pack and compiled objects; no new candidate, selection, input, KVM run or agent credit. Sources retain {counts["source_KVM_guests"]} KVM guests/{counts["source_checked_Git_jobs"]:,} matching Git outputs/{counts["source_CRC_boundaries"]:,} CRC boundaries on eight vCPUs; shared host and HPET. Harness/reporting/billing remain unpriced; generic verifier extensions/cap 2,048 versus upstream 256, whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{location}/` (compressed snapshots in `{plan["raw_backing"]}`).\n'
    fields = ['kind', 'cohort', 'copy', 'selected_jobs', 'savings_ns', 'qualification_only_ns',
              'full_rollout_charged_ns', 'observed_audit_charged_ns', 'metric', 'value', 'source']
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    data = stream.getvalue().encode()
    assert len(data) <= 1_000_000
    (dest/'analysis.md').write_text(text)
    (dest/'results.csv').write_bytes(data)
    for name, value in [('analysis.md.gz', text.encode()), ('report.csv.gz', data), ('executed-report.py.gz', Path(__file__).read_bytes())]:
        (raw/name).write_bytes(gzip.compress(value))
    print(text, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('raw', type=Path)
    parser.add_argument('--report-dir', type=Path)
    args = parser.parse_args()
    report(args.raw.absolute(), args.report_dir)
