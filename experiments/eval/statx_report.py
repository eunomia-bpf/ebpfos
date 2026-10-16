#!/usr/bin/env python3
"""Extract bounded statx entry spans and complete syscall-workload costs."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from budget_report import rows, text, write, median, percentile
HERE = Path(__file__).resolve().parent
CASES = [("fd-empty-path", "ordinary"), ("fd-empty-path", "unique"), ("pathname", "ordinary"), ("pathname", "unique")]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    a = p.parse_args()
    completions, checks, loads, jobs, loops, spans, exclusions, misses, switches, gaps, admissions = ([] for _ in range(11))
    images, bodies = set(), defaultdict(set)
    for command in sorted(a.raw.rglob('*-command.json.gz')):
        arm = command.name.removesuffix('-command.json.gz')
        root = command.parent/arm
        group = command.parent.parent.name
        repetition = command.parent.name
        key = dict(observation=group, repetition=repetition, arm=arm)
        summary = json.loads(text(root/'summary.json.gz'))
        assert int(text(root/'controller.rc.gz')) == 0 and summary['errors'] == 0 and summary['functions'] == 1
        images.add(json.loads(text(command))['image_sha256'])
        entry = rows(root/'entry-bytes.csv.gz')
        assert all(r['matched'] == '1' for r in entry)
        assert [text(root/('clock-'+part+'.gz')).strip() for part in ['before', 'after']] == ['tsc', 'tsc']
        completions.append(dict(**key, installed_entries=0 if summary['native'] else 1, observed_entries=summary['observed'], controller_errors=summary['errors'], entry_byte_checks=len(entry)))
        for r in rows(root/'checks.csv.gz'):
            assert r['passed'] == '1', (root, r)
            if not r['check'].startswith('read-native'): checks.append(dict(**key, **r))
        for r in rows(root/'workloads.csv.gz'):
            assert r['rc'] == '0'
            job = dict(r)
            if r['workload'] == 'memory-mappings': job['workload'] = 'statx'
            jobs.append(dict(**key, **job))
            bodies[job['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
            if job['workload'] != 'statx': continue
            values = rows(root/('extra-'+r['sequence']+'-statx.csv.gz'))
            assert len(values) == 4
            for v in values:
                case = int(v['case'])
                assert (v['route'], v['mount_id_kind']) == CASES[case]
                assert v['calls'] == '50000' and v['validation_calls'] == '1' and v['data_ok'] == '1'
                assert int(v['filesystem_magic'], 16) == 0x01021994
                loops.append(dict(**key, sequence=r['sequence'], version=r['version'], identity_checks_per_call=2, **v))
        observer_rows = rows(root/'observer-misses.csv.gz')
        assert all(r['recursion_misses'] == '0' for r in observer_rows)
        misses.append(dict(**key, observer_programs=len(observer_rows), recursion_misses=sum(int(r['recursion_misses']) for r in observer_rows)))
        if not summary['native']:
            assert "invalid mem access 'scalar'" in text(root/'faulty-replacement.verifier.gz')
            for version, suffix in [('1', 'first'), ('2', 'second')]:
                stem = 'vfs_statx_path-'+suffix
                export = next(r for r in rows(root/(stem+'.exports.csv.gz')) if r['function'] == 'vfs_statx_path')
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', text(root/(stem+'.verifier.gz')))
                assert match and match[2] == '1000000'
                admissions.append(dict(**key, function='vfs_statx_path', version=version, root_jit_bytes=export['jit_bytes'], processed_instructions=match[1], instruction_limit=match[2]))
        aggregate = defaultdict(lambda: defaultdict(int))
        for r in rows(root/'spans.csv.gz'):
            assert r['function'] == 'vfs_statx_path'
            if r['sample'] in ['0', '']:
                for field in ['entries', 'total', 'omitted', 'unpaired', 'migrated', 'switched', 'entry_lost']: aggregate[r['version']][field] += int(r[field])
        for version, values in aggregate.items():
            expected = sum(int(r['calls'])+int(r['validation_calls']) for r in loops if all(r[k] == key[k] for k in key) and r['version'] == version)
            assert values['entries'] == expected, (root, version, values, expected)
            assert values['entries'] == values['total']+values['unpaired']+values['migrated']+values['switched']+values['entry_lost']
            exclusions.append(dict(**key, version=version, **values))
        states = root/'state-spans.csv.gz'
        if states.exists():
            samples, counts = defaultdict(list), defaultdict(int)
            for r in rows(states):
                assert r['merge_next'] == '0' and r['returned_true'] == '0'
                identity = r['version'], int(r['relation'])
                samples[identity].append(int(r['ns']))
                if r['sample'] == '0': counts[identity] += int(r['total'])
            for (version, case), values in sorted(samples.items()):
                route, kind = CASES[case]
                spans.append(dict(**key, version=version, case=case, route=route, mount_id_kind=kind, calls=counts[(version, case)], samples=len(values), minimum_ns=min(values), median_ns=median(values), p95_ns=percentile(values, .95), p99_ns=percentile(values, .99), maximum_ns=max(values)))
            for version, values in aggregate.items(): assert sum(n for (v, _), n in counts.items() if v == version) == values['total']
        loads.extend(dict(**key, **r) for r in rows(root/'loads.csv.gz'))
        changes = rows(root/'switch.csv.gz')
        switches.extend(dict(**key, kind=('initial-native-publication' if r['from'] == '0' else 'compiled-retarget' if r['from'] != r['to'] else 'unchanged-selection') if r['step'].startswith('loaded-switch-') else r['step'], **r) for r in changes)
        windows = [(int(r['begin_ns']), int(r['end_ns'])) for r in changes if r['step'].startswith('loaded-switch-')]
        intervals = defaultdict(list)
        for r in rows(root/'heartbeat.csv.gz'):
            end = int(r['actual_ns']); begin = end-int(r['gap_ns'])
            intervals['overlaps-switch' if any(begin < hi and end >= lo for lo, hi in windows) else 'outside-switch'].append(int(r['gap_ns']))
        for window, values in intervals.items(): gaps.append(dict(**key, window=window, samples=len(values), median_ns=median(values), p99_ns=percentile(values, .99), maximum_ns=max(values)))
    assert len(completions) == 8 and len(images) == 1
    for workload, values in bodies.items(): assert len(values) == 1, (workload, 'output differs')
    comparisons = []
    for r in spans:
        if r['version'] == '0': continue
        baseline = next(b for b in spans if b['repetition'] == r['repetition'] and b['version'] == '0' and b['case'] == r['case'])
        comparisons.append(dict(repetition=r['repetition'], version=r['version'], case=r['case'], route=r['route'], mount_id_kind=r['mount_id_kind'], native_median_ns=baseline['median_ns'], compiled_median_ns=r['median_ns'], median_difference_ns=r['median_ns']-baseline['median_ns'], native_p99_ns=baseline['p99_ns'], compiled_p99_ns=r['p99_ns']))
    ratios = []
    for observation, repetition, case in sorted({(r['observation'], r['repetition'], r['case']) for r in loops}):
        selected = [r for r in loops if (r['observation'], r['repetition'], r['case']) == (observation, repetition, case)]
        baseline = [float(r['ns_per_call']) for r in selected if r['version'] == '0']
        for version in ['1', '2']:
            values = [float(r['ns_per_call']) for r in selected if r['version'] == version]
            ratios.append(dict(observation=observation, repetition=repetition, case=case, version=version, route=CASES[int(case)][0], mount_id_kind=CASES[int(case)][1], native_samples=len(baseline), compiled_samples=len(values), native_ns_per_call=median(baseline), compiled_ns_per_call=median(values), compiled_over_native=median(values)/median(baseline)))
    job_ratios = []
    for observation, repetition, workload in sorted({(r['observation'], r['repetition'], r['workload']) for r in jobs}):
        selected = [r for r in jobs if (r['observation'], r['repetition'], r['workload']) == (observation, repetition, workload)]
        baseline = [int(r['duration_ns']) for r in selected if r['version'] == '0']
        for version in ['1', '2']:
            values = [int(r['duration_ns']) for r in selected if r['version'] == version]
            job_ratios.append(dict(observation=observation, repetition=repetition, workload=workload, version=version, native_samples=len(baseline), compiled_samples=len(values), native_median_ns=median(baseline), compiled_median_ns=median(values), compiled_over_native=median(values)/median(baseline)))
    distortion = []
    for repetition, version, case in sorted({(r['repetition'], r['version'], r['case']) for r in loops}):
        selected = [r for r in loops if (r['repetition'], r['version'], r['case']) == (repetition, version, case)]
        ordinary = [float(r['ns_per_call']) for r in selected if r['observation'] == 'ordinary']
        observed = [float(r['ns_per_call']) for r in selected if r['observation'] == 'observed']
        distortion.append(dict(repetition=repetition, version=version, case=case, ordinary_ns_per_call=median(ordinary), observed_ns_per_call=median(observed), observed_over_ordinary=median(observed)/median(ordinary)))
    publications = []
    for observation, repetition, kind in sorted({(r['observation'], r['repetition'], r['kind']) for r in switches if r['step'].startswith('loaded-switch-')}):
        values = [int(r['duration_ns']) for r in switches if (r['observation'], r['repetition'], r['kind']) == (observation, repetition, kind)]
        publications.append(dict(observation=observation, repetition=repetition, kind=kind, requests=len(values), median_ns=median(values), p99_ns=percentile(values, .99), maximum_ns=max(values)))
    coverage = [dict(**{k:r[k] for k in ['observation','repetition','arm','version']}, function='vfs_statx_path', observed_entries=r['entries'], paired_spans=r['total']) for r in exclusions]
    for path, data in [('overhead/statx-spans.csv', spans), ('overhead/statx-comparisons.csv', comparisons), ('overhead/statx-exclusions.csv', exclusions), ('overhead/statx-loops.csv', loops), ('overhead/statx-ratios.csv', ratios), ('overhead/statx-workloads.csv', jobs), ('overhead/statx-job-ratios.csv', job_ratios), ('overhead/statx-observer-cost.csv', distortion), ('coverage/statx-calls.csv', coverage), ('coverage/statx-observer-misses.csv', misses), ('safety/statx-completions.csv', completions), ('safety/statx-checks.csv', checks), ('safety/statx-admissions.csv', admissions), ('switching/statx-requests.csv', switches), ('switching/statx-loads.csv', loads), ('switching/statx-disruption.csv', gaps), ('switching/statx-summary.csv', publications)]: write(HERE/path, data)
    print(json.dumps(dict(image_sha256=next(iter(images)), completions=completions, jobs=len(jobs), timed_statx_calls=sum(int(r['calls']) for r in loops), calibration_calls=sum(int(r['validation_calls']) for r in loops), spans=spans, comparisons=comparisons, exclusions=exclusions, ratios=ratios, job_ratios=job_ratios, observer_distortion=distortion, publications=publications, cold_faulty_refusals=sum(r['check']=='faulty-real-replacement-rejected' for r in checks), total_entry_checks=sum(r['entry_byte_checks'] for r in completions)), indent=2))


if __name__ == '__main__': main()
