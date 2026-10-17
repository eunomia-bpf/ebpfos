#!/usr/bin/env python3
"""Reconcile PoC8's separate measurements; perform no builds or guest execution."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
STUDIES = {
    'task-component-cost': ('ordinary calls', 'wk-task-component-cost-20261017T131417Z'),
    'task-switch-matrix': ('switching observations', 'wk-task-switch-matrix-20261017T123358Z'),
    'task-agent-cold-horizon': ('cold-inclusive usefulness', 'wk-task-agent-cold-horizon-20261017T143328Z'),
    'task-agent-preflight': ('native-profile abstention', 'wk-task-agent-preflight-20261017T150128Z'),
}


def read(study, table):
    path = (HERE / 'preflight-attempts.csv' if study == 'task-agent-preflight' and table == 'attempts'
            else BASE / study / (table + '.csv'))
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def yes(value):
    assert value in ('True', 'False', '1', '0'), value
    return value in ('True', '1')


def write(out, name, rows):
    assert rows, name
    path = out / (name + '.csv')
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert path.stat().st_size <= 1_000_000, path


def episode_readback(study, load=read):
    """Cross-check charged walls against stage sums and actual matched jobs."""
    costs = defaultdict(dict)
    for row in load(study, 'cost-components'):
        key = row['arm'], row['copy']
        assert row['component'] not in costs[key], ('duplicate stage', key)
        value = int(row['charged_ns'])
        assert value >= 0
        costs[key][row['component']] = value
    jobs = defaultdict(lambda: defaultdict(list))
    for row in load(study, 'native-work-matches'):
        assert yes(row.get('matched', row.get('matched_logical_work')))
        jobs[row['arm'], row['copy']][row['form']].append(
            (row.get('client', 'N'), int(row['units'])))
    output = []
    source = load(study, 'episode-comparisons')
    assert len({(r['arm'], r['copy']) for r in source}) == len(source)
    for row in source:
        key = row['arm'], row['copy']
        forms = jobs[key]
        assert set(forms) == {'native-before', 'agent', 'native-after'}, key
        signatures = [sorted(form) for form in forms.values()]
        assert all(s == signatures[0] for s in signatures), ('different useful work', key)
        assert sum(n for _, n in signatures[0]) == int(row['matched_units']), key
        charged = int(row['charged_agent_ns'])
        assert sum(costs[key].values()) == charged, ('missing/double charge', key)
        native_before, native_after = int(row['native_before_ns']), int(row['native_after_ns'])
        saving = min(native_before, native_after) - charged
        assert saving == int(row['signed_saving_vs_faster_native_ns']), key
        episode = int(row.get('agent_episode_ns', row.get('agent_wall_ns')))
        cold, retirement = int(row['cold_charge_ns']), int(row['retirement_charge_ns'])
        assert charged == episode + cold + retirement, key
        output.append(dict(study=study, arm=row['arm'], copy=row['copy'],
                           initial_keep=row.get('initial_keep', 'False'),
                           matched_units=int(row['matched_units']),
                           native_before_ns=native_before, native_after_ns=native_after,
                           cold_charge_ns=cold, episode_ns=episode,
                           retirement_charge_ns=retirement, charged_agent_ns=charged,
                           signed_saving_ns=saving, positive=saving > 0,
                           scope='Guest charged episode; tools/startup/common setup excluded'))
    totals = load(study, 'episode-totals')
    assert {r['arm'] for r in totals} == {r['arm'] for r in output}
    for row in totals:
        group = [r for r in output if r['arm'] == row['arm']]
        assert len(group) == int(row['episodes'])
        assert sum(r['charged_agent_ns'] for r in group) == int(row['charged_agent_ns'])
        signed = row.get('sum_signed_saving_ns', row.get('sum_signed_saving_vs_faster_native_ns'))
        assert sum(r['signed_saving_ns'] for r in group) == int(signed)
    return output


def reconcile(out, load=read):
    out.mkdir(parents=True, exist_ok=True)
    studies, clocks = [], []
    for study, (dimension, raw) in STUDIES.items():
        counts = {r['metric']: int(r['value']) for r in load(study, 'counts')}
        loaded = counts.get('loaded_bodies', counts.get('loaded_graphs'))
        assert loaded == counts['released_graphs'] and counts['failed_checks'] == 0
        assert counts['new_whole_image_credit'] == 0
        attempts = [r for r in load(study, 'attempts') if r['stage'] == 'KVM']
        assert len(attempts) == counts['kvm_boots']
        for row in attempts:
            assert int(row['rc']) == 0
            assert row['clock'] == 'CLOCK_MONOTONIC' and row['actual_before'] == row['actual_after'] == 'tsc', ('clock changed', study, row)
            clocks.append(dict(study=study, arm=row['arm'], image_sha256=row['image_sha256'],
                               clock=row['clock'], before=row['actual_before'], after=row['actual_after'],
                               scope='Existing included attempt; same clock does not match boot history or isolate binding price'))
        studies.append(dict(study=study, dimension=dimension,
                            included_kvm_boots=counts['kvm_boots'],
                            excluded_kvm_boots=counts.get('excluded_kvm_boots', 0),
                            checks=counts['checks'], loaded_graphs=loaded,
                            released_graphs=counts['released_graphs'], new_name_credit=0,
                            raw='results/' + raw + '/', analysis='../' + study + '/analysis.md',
                            scope='Existing committed KVM extracts; no new execution'))
    assert len({r['image_sha256'] for r in clocks}) == 1
    calls = load('task-component-cost', 'pooled')
    contrasts = load('task-component-cost', 'contrasts')
    for row in load('task-component-cost', 'input-matches'):
        assert yes(row['matched']) and int(row['forms']) == 4
    for row in calls:
        # Native-only shams must never become compiled-call observations.
        expected = '-1' if row['arm'].startswith('sham-') else row['label_version']
        assert row['actual_version'] == expected, ('native sham mislabeled', row)
    for row in contrasts:
        expected = '-1' if row['arm'].startswith('sham-') else row['label_version']
        assert row['actual_version'] == expected
        b, a, measured = (float(row[k]) for k in
                          ('native_before_median_ns', 'native_after_median_ns', 'measured_median_ns'))
        assert measured - (b + a) / 2 == float(row['delta_vs_native_mean_ns'])
    matrix = load('task-switch-matrix', 'matrix-summary')
    arms = load('task-switch-matrix', 'arm-summary')
    intervals = load('task-switch-matrix', 'intervals')
    for row in arms:
        group = [r for r in intervals if r['arm'] == row['arm']]
        selections = [r for r in group if int(r['copy']) >= 0]
        lifecycle = [r for r in group if r['phase'] in ('cold-cohort-load', 'graph-retirement')]
        assert len(selections) == int(row['selections'])
        assert sum(int(r['complete_pairs']) > 0 for r in selections) == int(row['windows_with_complete_pairs'])
        assert sum(int(r['completions']) for r in selections) == int(row['selection_completions'])
        assert len(lifecycle) == int(row['lifecycle_windows'])
        assert sum(int(r['complete_pairs']) > 0 for r in lifecycle) == int(row['lifecycle_windows_with_complete_pairs'])
    for row in matrix:
        group = [r for r in arms if r['pacing'] == row['pacing'] and r['sharing'] == row['sharing']]
        assert len(group) == int(row['boots'])
        for field in ('worker_pairs', 'selections', 'windows_with_complete_pairs', 'selection_completions',
                      'lifecycle_windows', 'lifecycle_windows_with_complete_pairs'):
            assert sum(int(r[field]) for r in group) == int(row[field]), field
    episodes = episode_readback('task-agent-cold-horizon', load) + episode_readback('task-agent-preflight', load)
    totals = []
    for study in ('task-agent-cold-horizon', 'task-agent-preflight'):
        for row in load(study, 'episode-totals'):
            group = [r for r in episodes if r['study'] == study and r['arm'] == row['arm']]
            totals.append(dict(study=study, arm=row['arm'], episodes=len(group),
                               positive_episodes=sum(r['positive'] for r in group),
                               signed_saving_ns=sum(r['signed_saving_ns'] for r in group),
                               kept_nonpositive_episodes=sum(yes(r['initial_keep']) and not r['positive'] for r in group)))
    preflight = load('task-agent-preflight', 'arm-counts')
    compositions = load('task-agent-preflight', 'live-compilation')
    for row in preflight:
        compiled = [r for r in compositions if r['arm'] == row['arm']]
        if not yes(row['proposed']):
            assert not compiled and int(row['loaded_graphs']) == int(row['released_graphs']) == 0
            assert int(row['wait_ns']) == int(row['admission_ns']) == 0
    for study in ('task-agent-cold-horizon', 'task-agent-preflight'):
        for row in load(study, 'observed-entry'):
            assert int(row['actual']) == int(row['expected']) > 0 and int(row['control_hits']) == 0
    questions = [
        dict(question='coverage', supported='RT derives an eleven-export task view from nine base graphs,one peer graph and new munmap while the peer sleeps;two memory exports remain in the separate agent loop', evidence='task-derive-scope.csv;task-derive-readback.csv;../../../rt-live/task-derive-analysis.md;../../../wk-whole-kernel/linked-coverage/analysis.md', open='All-eBPF closure and all-member execution remain unmeasured', next_product_work='Compile/verify current native boundaries; use the existing census and RT intake'),
        dict(question='ordinary-call overhead', supported='Same-clock matched memory calls retain shams and signed strata; separate unchanged sched_yield copies cost 2.21–2.26x native whole syscalls', evidence='call-costs.csv;call-contrasts.csv;../../../wk-whole-kernel/sched-call-cost/contrasts.csv', open='Whole successful syscalls do not isolate binding cost or prove near-native whole-system cost', next_product_work='Measure the next executing closed component with the same reader; do not subtract unrelated boot histories'),
        dict(question='switching', supported='Per-task selections and worker progress stay separate; global scheduler-entry study witnesses complete pairs in 24/24 active worker/request cells and 24/24 sham cells', evidence='switching-cells.csv;../task-switch-matrix/intervals.csv;../../../wk-whole-kernel/sched-switch-progress/worker-windows.csv;../../../wk-whole-kernel/sched-switch-progress/baseline.csv', open='Per-task route still lacks complete pairs in 185/192 selections; separate global route is no causal repair or machine-wide pause bound', next_product_work='Keep request span, actual route, complete-pair resolution and full worker tails separate'),
        dict(question='safety', supported='Actual verifier loads and native-control exclusion;resident derivation retains sleeping peer graphs,rejects four cold failures without descriptor leaks and retires all21 graphs', evidence='studies.csv;preflight.csv;task-derive-scope.csv;../../../rt-live/task-derive-data/compatibility-obligations.csv', open='Native Linux still owns locking/lifetime/permission boundaries; no general mixed-version compatibility proof', next_product_work='Close the actual component boundaries and exercise failure/state-effect obligations'),
        dict(question='usefulness and evolution', supported='Live native profile -> verified source change -> chosen-task keep/rollback;separate eight-boot crypto work shows unlocked conditional benefit and zero locked predicate calls', evidence='episode-costs.csv;episode-totals.csv;preflight.csv;crypto-scope.csv;../../crypto-continuation/analysis.md', open='One kept long episode loses 330ms; every preflight primary boot sum is negative; tools/startup/common setup excluded', next_product_work='Current PoC8 attempt stopped unaccepted;close real component boundaries before further timing;feed complete paid costs and losses into the existing agent loop'),
    ]
    for name, rows in [('studies', studies), ('clocks', clocks), ('call-costs', calls), ('call-contrasts', contrasts),
                       ('switching-cells', matrix), ('episode-costs', episodes),
                       ('episode-totals', totals), ('preflight', preflight), ('questions', questions)]:
        write(out, name, rows)
    return dict(new_kvm_calls=0, studies=len(studies), episode_comparisons=len(episodes),
                call_contrasts=len(contrasts), switching_cells=len(matrix),
                kept_nonpositive_episodes=sum(r['kept_nonpositive_episodes'] for r in totals))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=HERE)
    args = p.parse_args()
    print(reconcile(args.out))
