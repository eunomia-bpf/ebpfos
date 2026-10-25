#!/usr/bin/env python3
"""Check frozen choices, actual admissions and held-out paired application cost."""
import argparse
import csv
import gzip
import json
import random
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan

here = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument('--raw', type=Path, default=Path('results/rt-learned-process-policies-20261024-01'))
p.add_argument('--out', type=Path, default=here / 'results.csv')
p.add_argument('--runs', nargs='+', default=['observed', 'priced-1', 'priced-2'])
a = p.parse_args()
def value(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(root, arm, name):
    return list(csv.DictReader(gzip.decompress((root / arm / (name + '.gz')).read_bytes()).decode().splitlines()))

columns = ['kind', 'run', 'arm', 'group', 'cell', 'metric', 'value', 'low', 'high', 'detail']
rows = []
def add(**items):
    rows.append({key: items.get(key, '') for key in columns})

def interval(samples, seed):
    rng = random.Random(seed)
    medians = sorted(statistics.median(rng.choices(samples, k=len(samples))) for _ in range(20000))
    return medians[500], medians[19499]

total_checks = total_queries = total_observed = 0
for label in a.runs:
    root = a.raw / label
    plan = value(root / 'plan.json.gz')
    check_plan(plan, root)
    replies = [json.loads(line) for line in gzip.decompress((root / 'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
    assert len(replies) == 14 and all(v['errno'] == 0 for v in replies)
    assert [v['op'] for v in replies] == ['link', 'link', 'spawn', 'link', 'offer_view', 'link', 'offer_view', 'unlink', 'commit', 'retire', 'offer_view', 'join', 'retire', 'status']
    assert replies[2]['pid'] == replies[11]['pid'] and replies[11]['children_drained']
    for i in [0, 1, 3, 5]:
        assert len(replies[i]['functions']) == 2 and all(v['applied'] for v in replies[i]['functions'])
    assert all(replies[i]['acknowledged'] for i in [4, 6, 10])
    assert replies[9]['bindings'] == replies[9]['active'] == []
    programs = replies[-1]['programs']
    assert len(programs) == 8 and all(not v['resident'] and v['lookup_errno'] == -2 for v in programs)
    add(kind='framework', run=label, metric='two_export_batches_admitted_and_published', value=4,
        detail='two initial versions and two delivered after both process groups start; producer references retired before timed work')
    add(kind='retirement', run=label, metric='tracked_root_ids_absent_after_join', value=8)
    if label.startswith('priced'):
        assert not plan['sessions'][0].get('environment')
        assert 'observer.o' not in plan['files']
    else:
        assert 'RT_LINK_COUNT_PLAN' in plan['sessions'][0]['environment']

    for arm in ['native', 'compiled']:
        applications = {}
        training = table(root, arm, 'policy-training.csv')
        choices = table(root, arm, 'policy-choices.csv')
        assert len(training) == 64 and len(choices) == 2
        assert {int(v['block']) for v in training} == set(range(8))
        selected = {}
        for group in range(2):
            costs = {policy: [int(v['cost_ns']) for v in training if int(v['group']) == group and int(v['policy']) == policy]
                     for policy in [1, 2]}
            assert all(len(v) == 16 for v in costs.values())
            medians = {policy: (sorted(v)[7] + sorted(v)[8]) // 2 for policy, v in costs.items()}
            chosen = min(medians, key=lambda policy: (medians[policy], policy))
            recorded = next(v for v in choices if int(v['group']) == group)
            assert int(recorded['policy']) == chosen and int(recorded['median_ns']) == medians[chosen]
            assert recorded['samples'] == '16' and recorded['pilot_blocks'] == '8' and recorded['validation_blocks'] == '24'
            selected[group] = chosen
            add(kind='frozen choice', run=label, arm=arm, group=group, metric='policy', value=chosen,
                detail='pilot-only median; 1=original, 2=eager; choices never updated from validation costs')
            data = table(root, arm, f'applications-{group}.csv')
            applications[group] = data
            assert len(data) == 160 and len({v['pid'] for v in data}) == 1
            assert all(v['pid'] == v['pgrp'] and v['errors'] == '0' for v in data)
            calls = table(root, arm, 'session-0/call-counts-pid.csv') if label == 'observed' and arm == 'compiled' else []
            selected_child_calls = selected_children = group_calls = 0
            for v in data:
                cell, block = v['cell'], int(v['block'])
                if cell in ['native', 'unchanged', 'eager']:
                    expected = {'native': 0, 'unchanged': 1, 'eager': 2}[cell]
                elif block >= 8:
                    expected = selected[group] if cell == 'per-process' else 3 - selected[group]
                elif cell == 'per-process':
                    expected = 1 if group else 2
                else:
                    expected = 2 if group else 1
                assert int(v['version']) == (expected if arm == 'compiled' else 0)
                assert int(v['view_slot']) == (0 if expected == 0 else expected + 2)
                total_queries += int(v['queries'])
                if label == 'observed' and arm == 'compiled':
                    assert int(v['child_pid']) > 0
                    actual = [c for c in calls if c['tgid'] == v['child_pid']]
                    if expected == 0:
                        assert not actual
                    else:
                        assert {int(c['version']) for c in actual} == {expected + 2}
                        assert {c['function'] for c in actual} == {'__x64_sys_mmap', '__x64_sys_munmap'}
                        count = sum(int(c['calls']) for c in actual)
                        assert count > 0
                        group_calls += count
                        if block >= 8 and cell == 'per-process':
                            selected_child_calls += count
                            selected_children += 1
            controls = table(root, arm, f'checks-{group}.csv')
            assert controls and all(v['errors'] == '0' for v in controls)
            total_checks += len(controls)
            if label == 'observed' and arm == 'compiled':
                assert selected_children == 24
                total_observed += group_calls
                add(kind='observed process-group entries', run=label, arm=arm, group=group,
                    metric='calls_in_24_selected_validation_children', value=selected_child_calls,
                    detail='actual child PID per job joins to kernel counters; only the frozen selected version executes')
                add(kind='observed process-group entries', run=label, arm=arm, group=group,
                    metric='all_non_native_cell_calls', value=group_calls,
                    detail='all 128 non-native jobs joined by actual CLI child PID; native jobs have no compiled entries')

        pairs = table(root, arm, 'pairs.csv')
        assert len(pairs) == 160 and all(v['errors'] == '0' for v in pairs)
        if label == 'observed' and arm == 'compiled':
            assert applications[0][0]['pid'] != applications[1][0]['pid']
            distinct = 0
            for left, right in zip(applications[0], applications[1]):
                assert (left['block'], left['cell'], left['sequence']) == (right['block'], right['cell'], right['sequence'])
                distinct += int(left['version'] != right['version'] and left['version'] != '0' and right['version'] != '0')
            add(kind='observed different versions', run=label, arm=arm,
                metric='paired_jobs_using_different_compiled_versions', value=distinct,
                detail='two distinct process groups; actual CLI child IDs validate every non-native job; work-window overlap does not prove simultaneous BPF execution')
        pilot_ns = sum(int(v['makespan_ns']) for v in pairs if int(v['block']) < 8)
        add(kind='pilot charge', run=label, arm=arm, metric='all_40_pilot_cells_ns', value=pilot_ns,
            detail='all pilot work included separately; not amortized by the reported held-out gain')
        blocks = {b: {v['cell']: int(v['makespan_ns']) for v in pairs if int(v['block']) == b} for b in range(8, 32)}
        ratios = [v['per-process'] / min(v[cell] for cell in ['native', 'unchanged', 'eager']) for v in blocks.values()]
        ratio = statistics.median(ratios)
        low, high = interval(ratios, '20261024-' + label + '-' + arm)
        add(kind='held-out benefit' if label.startswith('priced') and arm == 'compiled' else 'instrumented or native control',
            run=label, arm=arm, metric='gain_percent_vs_per_block_best_uniform', value=(1 - ratio) * 100,
            low=(1 - high) * 100, high=(1 - low) * 100,
            detail='24 validation blocks; 20000 paired-block bootstrap; native/original/eager uniform oracle, all observations retained')
        for cell in ['native', 'unchanged', 'eager', 'per-process', 'reverse']:
            add(kind='validation completion', run=label, arm=arm, cell=cell, metric='median_ns',
                value=statistics.median(v[cell] for v in blocks.values()))
        add(kind='co-running work', run=label, arm=arm, metric='selected_validation_pairs_with_positive_overlap',
            value=sum(int(v['overlap_ns']) > 0 for v in pairs if int(v['block']) >= 8 and v['cell'] == 'per-process'))
        if arm == 'compiled':
            add(kind='choice scope', run=label, arm=arm, metric='different_policies_selected', value=int(selected[0] != selected[1]))
        version = gzip.decompress((root / arm / 'version.gz').read_bytes()).decode().strip()
        add(kind='identity', run=label, arm=arm, metric='executed_kernel', value=version)

    for path in sorted((root / 'compiled/session-0').glob('candidate*.verifier.gz')):
        processed = re.findall(r'processed (\d+) insns \(limit 1000000\)', gzip.decompress(path.read_bytes()).decode())
        assert processed
        add(kind='actual admission', run=label, metric='processed_instructions', value=processed[-1], detail=str(path))

failed = a.raw / 'initial-native-loader-refusal'
failed_boots = 0
if failed.exists():
    for arm in ['native', 'compiled']:
        serial = gzip.decompress((failed / (arm + '-serial.log.gz')).read_bytes())
        assert b'RT_COMPONENT_COMPLETE' in serial
        failed_boots += 1
    assert b'cannot open shared object file' in gzip.decompress((failed / 'native-serial.log.gz').read_bytes())
    add(kind='retained failure', metric='initial_native_loader_refusals', value=1,
        detail='missing slash on native executable argument; both guest transcripts retained; no performance credit or verifier-rejection attribution')
warm = a.raw / 'initial-warmup-refusal'
if warm.exists():
    for arm in ['native', 'compiled']:
        assert b'RT_COMPONENT_COMPLETE' in gzip.decompress((warm / (arm + '-serial.log.gz')).read_bytes())
        failed_boots += 1
    attempts = [json.loads(line) for line in gzip.decompress((warm / 'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
    assert attempts[2]['errno'] == -71 and attempts[2]['reason'] == 'workload_not_ready' and attempts[2]['wait_status'] == 1536
    add(kind='retained failure', metric='initial_compiled_startups_failed_before_pilot', value=1,
        detail='worker exit during CLI warm-up; exact old predicate unrecorded; CPU-stability check previously preceded initial affinity; final cohort pins before warm-up and retains all checks')
prior = a.raw / 'before-initial-affinity'
if prior.exists():
    for label in ['observed', 'priced-1', 'priced-2']:
        for arm in ['native', 'compiled']:
            assert b'RT_COMPONENT_COMPLETE' in gzip.decompress((prior / label / (arm + '-serial.log.gz')).read_bytes())
            failed_boots += 1
    before = table(prior / 'priced-1', 'compiled', 'pairs.csv')
    blocks = {b: {v['cell']: int(v['makespan_ns']) for v in before if int(v['block']) == b} for b in range(8, 32)}
    samples = [v['per-process'] / min(v[c] for c in ['native', 'unchanged', 'eager']) for v in blocks.values()]
    lo, hi = interval(samples, '20261024-priced-1-compiled')
    add(kind='pre-repair negative', run='before-initial-affinity/priced-1', arm='compiled',
        metric='gain_percent_vs_per_block_best_uniform', value=(1 - statistics.median(samples)) * 100,
        low=(1 - hi) * 100, high=(1 - lo) * 100,
        detail='completed 24-block price copy before warm-up affinity repair; both groups selected original; retained, not pooled with the final recipe')
    failed_replies = [json.loads(v) for v in gzip.decompress((prior / 'priced-2/compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
    assert failed_replies[2]['errno'] == -71 and failed_replies[2]['reason'] == 'workload_not_ready'
    add(kind='retained failure', metric='second_pre_affinity_warmup_refusal', value=1,
        detail='before-initial-affinity/priced-2 has no timed compiled blocks; explicit CLI error diagnostics remained silent; exact old predicate not captured')
    add(kind='recipe repair', metric='warmup_affinity_and_actual_child_PID_recording', value=1,
        detail='all final runs use one binary; first measured CPU set before warm-up; no check weakened; actual job child PIDs support exact version attribution')
legacy = Path('results/rt-policy-selection-20261020-01/observed')
check_plan(value(legacy / 'plan.json.gz'), legacy)
add(kind='prior instrumented pilot', metric='KVM_boots_reused_not_new', value=2,
    detail=str(legacy) + '; existing October20 draft and native outputs retained; not pooled into fresh observer-free validation')
for v in table(legacy, 'compiled', 'policy-choices.csv'):
    add(kind='prior instrumented pilot', group=v['group'], metric='policy', value=v['policy'],
        detail='earlier choice only; no fresh timing or code-admission credit')
add(kind='summary', metric='new_KVM_boots', value=2 * len(a.runs) + failed_boots)
add(kind='summary', metric='shared_mapping_controls', value=total_checks)
add(kind='summary', metric='timed_SQL_queries_both_guests', value=total_queries)
add(kind='summary', metric='observed_process_group_compiled_calls', value=total_observed)
add(kind='scope', metric='new_function_names', value=0,
    detail='existing mmap/munmap graphs; native mapping/fault backend retained; no general mutable-writer compatibility or cost-free dispatch claim')
add(kind='identity', metric='application_compiler', value=value(a.raw / 'compiler-identity-command.json.gz')['stdout'].splitlines()[0])
with a.out.open('w') as f:
    writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert a.out.stat().st_size < 1_000_000
print(json.dumps([v for v in rows if v['kind'] == 'held-out benefit']))
