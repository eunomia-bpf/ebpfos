#!/usr/bin/env python3
"""Report retained guarded pools through growth, shrink and live kernel updates."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows, text, write, median, percentile
HERE = Path(__file__).resolve().parent
SIZES = [1, 8, 32, 64, 8, 1]


def policy(group, arm, version):
    if arm.startswith('native'): return 'native'
    if arm.startswith('identical'): return 'original-first' if str(version) == '1' else 'original-second'
    return ('revised' if str(version) == '1' else 'original') if group == 'ordinary/repeat-01' else ('original' if str(version) == '1' else 'revised')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    a = p.parse_args()
    data = defaultdict(list)
    images, outputs, checksums = set(), defaultdict(set), defaultdict(set)
    entry_counts = defaultdict(int)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm = command.name.removesuffix('-command.json.gz')
        base = command.parent / arm
        group = str(command.parent.relative_to(a.raw))
        key = dict(group=group, arm=arm)
        cmd = json.loads(text(command)); images.add(cmd['image_sha256'])
        assert '-enable-kvm' in cmd['argv']
        summary = json.loads(text(base / 'summary.json.gz'))
        native = arm.startswith('native')
        assert summary['functions'] == 339 and summary['errors'] == int(text(base / 'controller.rc.gz')) == 0
        assert bool(summary['native']) == native
        assert [text(base / ('clock-' + part + '.gz')).strip() for part in ['before', 'after']] == ['tsc', 'tsc']
        patches = rows(base / 'entry-bytes.csv.gz')
        assert all(r['matched'] == '1' for r in patches)
        for r in patches: entry_counts[r['function'], r['module'], r['version']] += 1
        data['completions'].append(dict(**key, functions=339, installed=0 if native else 339, errors=0, entry_checks=len(patches)))
        for r in rows(base / 'checks.csv.gz'):
            assert r['passed'] == '1', (base, r)
            if not r['check'].startswith('read-native'): data['checks'].append(dict(**key, **r))
        loads, changes = rows(base / 'loads.csv.gz'), rows(base / 'switch.csv.gz')
        data['loads'].extend(dict(**key, **r) for r in loads)
        data['requests'].extend(dict(**key, **r) for r in changes)
        fixed = {}
        jobs = rows(base / 'workloads.csv.gz'); assert len(jobs) == 10
        for r in jobs:
            assert r['rc'] == '0'
            source = r['workload']; job = dict(r)
            job['workload'] = 'guarded-resize' if source == 'memory-mappings' else source
            data['workloads'].append(dict(**key, policy=policy(group, arm, r['version']), **job))
            outputs[job['workload']].add(text(base / ('work-' + r['sequence'] + '-' + source + '.log.gz')))
            if source == 'memory-mappings': fixed['extra-' + r['sequence']] = r
        local = []
        for path in sorted(base.glob('*-resize.csv.gz')):
            stem = path.name.removesuffix('-resize.csv.gz')
            if stem.startswith('concurrent-extra-'): phase, version, role = 'concurrent', '', 'changing'
            elif stem == 'recovery-extra': phase, version, role = 'recovery', '0', 'native'
            elif stem.startswith('live-'):
                phase = 'before-refusal' if stem.startswith('live-before-') else 'after-refusal'
                version = stem.split('-')[2]; role = policy(group, arm, version)
            else:
                phase = 'fixed'; version = fixed[stem]['version']; role = policy(group, arm, version)
            stages = rows(path)
            assert len(stages) == 12 and [int(r['case']) for r in stages] == list(range(12))
            assert len({r['pid'] for r in stages}) == 1
            for mode in ['default-locked', 'explicit-unlock']:
                selected = [r for r in stages if r['mode'] == mode]
                assert [int(r['pool_size']) for r in selected] == SIZES
                assert len({r['first_address'] for r in selected}) == 1
                assert [int(r['created']) for r in selected] == [1, 7, 24, 32, 0, 0]
                assert [int(r['freed']) for r in selected] == [0, 0, 0, 0, 56, 7]
            for r in stages:
                c = int(r['case']); n = SIZES[c % 6]
                assert r['mode'] == ('default-locked' if c < 6 else 'explicit-unlock')
                assert int(r['step']) == c % 6 and int(r['pool_size']) == n
                assert r['updates'] == '16384' and r['words_per_update'] == '32'
                assert r['cow_checks'] == '2' and r['data_ok'] == '1' and int(r['first_address']) > 0
                assert int(r['end_ns']) - int(r['begin_ns']) == int(r['duration_ns']) > 0
                assert int(r['locked_kb']) == (4*n if c < 6 else 0)
                checksums[c].add(r['first_checksum'])
                row = dict(**key, phase=phase, block=stem, version=version, policy=role, **r)
                data['cases'].append(row); local.append(row)
            cleanup = rows(base / (stem + '-cleanup.csv.gz'))
            assert len(cleanup) == 2 and {r['pid'] for r in cleanup} == {stages[0]['pid']}
            for r in cleanup:
                assert r['created'] == r['freed'] == '64' and r['remaining_user_page_vmas'] == r['final_locked_kb'] == '0' and r['data_ok'] == '1'
                data['cleanup'].append(dict(**key, phase=phase, block=stem, **r))
            access = rows(base / (stem + '-access.csv.gz'))
            assert len(access) == 60 and all(r['passed'] == '1' and r['signal'] in ['7', '11'] for r in access)
            assert {(int(r['case']), int(r['buffer']), int(r['probe'])) for r in access} == {(c, i, test) for c in range(12) for i in ([0] if SIZES[c%6] == 1 else [0, SIZES[c%6]-1]) for test in range(3)}
            data['access'].extend(dict(**key, phase=phase, block=stem, **r) for r in access)
        assert sum(r['phase'] == 'fixed' for r in local) == 24
        assert sum(r['phase'] == 'recovery' for r in local) == (0 if native else 12)
        for r in changes:
            if not r['step'].startswith('loaded-switch-'): continue
            lo, hi = int(r['begin_ns']), int(r['end_ns'])
            intersections = [x for x in local if x['phase'] == 'concurrent' and int(x['begin_ns']) < hi and int(x['end_ns']) > lo]
            data['overlap'].append(dict(**key, step=r['step'], from_version=r['from'], to_version=r['to'], begin_ns=lo, end_ns=hi, intersecting_case_loops=len(intersections)))
        bins = defaultdict(list)
        for r in rows(base / 'heartbeat.csv.gz'):
            hi = int(r['actual_ns']); lo = hi - int(r['gap_ns'])
            overlap = any(lo < int(w['end_ns']) and hi >= int(w['begin_ns']) for w in changes if w['step'].startswith('loaded-switch-'))
            bins['overlaps-loaded-requests' if overlap else 'outside-loaded-requests'].append(int(r['gap_ns']))
        for window, values in bins.items(): data['heartbeat'].append(dict(**key, window=window, samples=len(values), median_ns=median(values), p99_ns=percentile(values, .99), maximum_ns=max(values)))
        if not native:
            for loaded in loads:
                assert loaded['rc'] == '0'
                name = loaded['function']; stem = name + ('-first' if loaded['version'] == '1' else '-second')
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', text(base / (stem + '.verifier.gz'))); assert match
                export = next(r for r in rows(base / (stem + '.exports.csv.gz')) if r['function'] == name)
                data['admissions'].append(dict(**key, function=name, version=loaded['version'], load_rc=0, jit_bytes=export['jit_bytes'], processed_instructions=match[1], instruction_limit=match[2], program_log_level=1))
            for stem, kind in [('invalid', 'bare scalar probe'), ('faulty-replacement', 'cold actual replacement')]:
                log = text(base / (stem + '.verifier.gz')); assert "invalid mem access 'scalar'" in log
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', log); assert match
                data['refusal-diagnostics'].append(dict(**key, kind=kind, source=stem, processed_instructions=match[1], instruction_limit=match[2]))
            refused = rows(base / 'live-refusal.csv.gz'); assert len(refused) == 6
            for r in refused:
                v, attempt = r['active_version'], r['attempt']
                assert r['admission_rc'] == '-13' and r['before_work_rc'] == r['after_work_rc'] == '0' and r['reported_state'] == v and r['entry_matched'] == '1'
                if arm.endswith('-counted'): assert r['counter_rc'] == '0' and int(r['after_window_calls']) > 0
                stem = 'live-faulty-' + v + '-' + attempt
                log = text(base / (stem + '.verifier.gz')); assert "invalid mem access 'scalar'" in log
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', log); assert match
                data['refusal-diagnostics'].append(dict(**key, kind='active actual replacement', source=stem, processed_instructions=match[1], instruction_limit=match[2]))
                data['refusals'].append(dict(**key, policy=policy(group, arm, v), **r))
                after = [x for x in local if x['block'] == 'live-after-' + v + '-' + attempt]; assert len(after) == 12
                lo, hi = min(int(x['begin_ns']) for x in after), max(int(x['end_ns']) for x in after)
                assert not [w for w in changes if w['operation'] in ['1', '4'] and w['result'] == '0' and int(w['begin_ns']) < hi and int(w['end_ns']) >= lo]
                following = min(int(w['begin_ns']) for w in changes if w['operation'] in ['1', '4'] and w['result'] == '0' and int(w['begin_ns']) > hi)
                data['refusal-work-order'].append(dict(**key, active_version=v, attempt=attempt, work_begin_ns=lo, work_end_ns=hi, next_publication_begin_ns=following, intervening_publications=0))
        attached, misses = rows(base / 'count-attachments.csv.gz'), rows(base / 'observer-misses.csv.gz')
        assert all(r['rc'] == '0' for r in attached)
        data['attachments'].extend(dict(**key, **r) for r in attached)
        data['misses'].append(dict(**key, programs=len(misses), recursion_misses=sum(int(r['recursion_misses']) for r in misses)))
        if arm.endswith('-counted'):
            assert len(attached) == (1 if native else 2)
            hits, decisions = rows(base / 'hits.csv.gz'), rows(base / 'decisions.csv.gz')
            total = sum(int(r['entries']) for r in hits)
            assert total == sum(int(r['entries']) for r in decisions)
            assert not sum(int(r['entries']) for r in decisions if r['key'] == '1024')
            data['totals'].append(dict(**key, entries=total, returns=total, decode_errors=0))
            data['hits'].extend(dict(**key, **r) for r in hits if int(r['entries']))
            for r in decisions:
                n = int(r['entries'])
                if not n: continue
                value = int(r['key']); encoding = value % 8; value //= 8; c = value % 16; value //= 16; slot = value % 2; phase = value // 2
                assert c < 12 and phase < 4
                v = 0 if native else slot+1
                data['decisions'].append(dict(**key, version=v, policy=policy(group, arm, v), phase=phase, case=c, cpu=r['cpu'], high_map_count=encoding//4, multiple_mm_users=(encoding%4)//2, returned_true=encoding%2, calls=n))
    assert len(data['completions']) == 8 and len(images) == 1 and len(data['admissions']) == 3390
    assert all(len(v) == 1 for v in outputs.values()) and all(len(v) == 1 for v in checksums.values()) and len(checksums) == 12
    benefit = []
    for group, c in sorted({(r['group'], r['case']) for r in data['cases'] if r['group'].startswith('ordinary') and r['phase'] == 'fixed'}, key=lambda item: (item[0], int(item[1]))):
        selected = [r for r in data['cases'] if r['group'] == group and r['case'] == c and r['phase'] == 'fixed']
        costs = {role: [float(r['ns_per_update']) for r in selected if r['policy'] == role] for role in ['native', 'original', 'revised', 'original-first', 'original-second']}
        assert [len(v) for v in costs.values()] == [2, 1, 1, 1, 1]
        benefit.append(dict(group=group, case=c, mode=selected[0]['mode'], step=selected[0]['step'], pool_size=selected[0]['pool_size'], native_ns=median(costs['native']), original_ns=costs['original'][0], revised_ns=costs['revised'][0], revised_over_original=costs['revised'][0]/costs['original'][0], identical_second_over_first=costs['original-second'][0]/costs['original-first'][0]))
    coverage = []
    for c in range(12):
        item = dict(case=c, mode='default-locked' if c<6 else 'explicit-unlock', step=c%6, pool_size=SIZES[c%6])
        for role in ['native', 'original', 'revised']:
            selected = [r for r in data['decisions'] if r['case'] == c and r['phase'] == 2 and r['policy'] == role]
            item[role+'_calls'] = sum(r['calls'] for r in selected)
            item[role+'_false_returns'] = sum(r['calls'] for r in selected if not r['returned_true'])
            item[role+'_high_map_calls'] = sum(r['calls'] for r in selected if r['high_map_count'])
            item[role+'_multi_user_calls'] = sum(r['calls'] for r in selected if r['multiple_mm_users'])
            item[role+'_cpus'] = '|'.join(sorted({r['cpu'] for r in selected}))
        coverage.append(item)
    job_ratios = []
    for group, name in sorted({(r['group'], r['workload']) for r in data['workloads'] if r['group'].startswith('ordinary')}):
        selected = [r for r in data['workloads'] if r['group']==group and r['workload']==name]
        native = [int(r['duration_ns']) for r in selected if r['policy']=='native']
        for role in ['original', 'revised', 'original-first', 'original-second']:
            compiled = [int(r['duration_ns']) for r in selected if r['policy']==role]
            job_ratios.append(dict(group=group, workload=name, policy=role, native_samples=len(native), compiled_samples=len(compiled), native_median_ns=median(native), compiled_ns=median(compiled), compiled_over_native=median(compiled)/median(native)))
    repeated = defaultdict(int)
    for r in data['checks']: repeated[tuple(r.items())] += 1
    data['checks'] = [dict(identity, observations=n) for identity, n in repeated.items()]
    tables = [('usefulness','cases'),('usefulness','cleanup'),('coverage','decisions'),('coverage','hits'),('coverage','totals'),('coverage','attachments'),('coverage','misses'),('overhead','workloads'),('switching','requests'),('switching','loads'),('switching','overlap'),('switching','heartbeat'),('switching','refusal-work-order'),('safety','completions'),('safety','checks'),('safety','admissions'),('safety','access'),('safety','refusals'),('safety','refusal-diagnostics')]
    for category, name in tables: write(HERE/category/('resize-'+name+'.csv'), data[name])
    write(HERE/'usefulness/resize-benefit.csv', benefit)
    write(HERE/'coverage/resize-cases.csv', coverage)
    write(HERE/'overhead/resize-job-ratios.csv', job_ratios)
    write(HERE/'safety/resize-entries.csv', [dict(function=k[0], module=k[1], version=k[2], matched_observations=n) for k,n in sorted(entry_counts.items())])
    print(json.dumps(dict(image_sha256=next(iter(images)), guests=8, jobs=len(data['workloads']), healthy_admissions=len(data['admissions']), entry_checks=sum(r['entry_checks'] for r in data['completions']), commands=len(data['cases'])//12, cases=len(data['cases']), updates=sum(int(r['updates']) for r in data['cases']), cow_checks=sum(int(r['cow_checks']) for r in data['cases']), access_faults=len(data['access']), created=sum(int(r['created']) for r in data['cleanup']), freed=sum(int(r['freed']) for r in data['cleanup']), active_refusals=len(data['refusals']), after_refusal_updates=sum(int(r['updates']) for r in data['cases'] if r['phase']=='after-refusal'), recovery_updates=sum(int(r['updates']) for r in data['cases'] if r['phase']=='recovery'), loaded_requests=len(data['overlap']), intersecting_requests=sum(r['intersecting_case_loops']>0 for r in data['overlap']), counter_totals=data['totals'], observer_misses=data['misses'], coverage=coverage, benefit=benefit, job_ratios=job_ratios, heartbeat=data['heartbeat']), indent=2))


if __name__ == '__main__': main()
