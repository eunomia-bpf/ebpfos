#!/usr/bin/env python3
"""Extract current-cohort execution and an integrated ordinary memory change."""
import argparse, csv, json, re
from collections import defaultdict
from pathlib import Path
from budget_report import text, rows, write, median, percentile

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    raw = p.parse_args().raw
    labels = {r['function']: r for r in rows(raw / 'cohort-labels.csv.gz')}
    previous = {r['function'] for r in csv.DictReader((HERE / 'coverage/ready267-entries.csv').open())
                if int(r['first_fixed_calls']) + int(r['second_fixed_calls']) > 0}
    outcomes, checks, loads, requests, gaps, work = [], [], [], [], [], []
    memory, threads, resources, refusals, attachments, misses, admissions = [], [], [], [], [], [], []
    entries, outputs = {}, defaultdict(set)
    for command_path in sorted(raw.rglob('*-command.json.gz')):
        arm = command_path.name.removesuffix('-command.json.gz')
        root = command_path.parent / arm
        group = str(command_path.parent.relative_to(raw))
        key = dict(group=group, arm=arm)
        command = json.loads(text(command_path))
        summary = root / 'summary.json.gz'
        rcfile = root / 'controller.rc.gz'
        if not rcfile.exists():
            outcomes.append(dict(**key, status='incomplete', controller_rc='', functions='', errors='',
                                 entry_checks=0, image_sha256=command['image_sha256']))
            continue
        rc = int(text(rcfile))
        loads.extend(dict(**key, **r) for r in rows(root / 'loads.csv.gz'))
        if not summary.exists():
            outcomes.append(dict(**key, status='setup-failed', controller_rc=rc, functions='', errors='',
                                 entry_checks=0, image_sha256=command['image_sha256']))
            assert rc != 0
            continue
        s = json.loads(text(summary))
        assert rc == s['errors'] == 0, (root, s)
        bs = rows(root / 'entry-bytes.csv.gz')
        assert all(r['matched'] == '1' for r in bs)
        assert [text(root / ('clock-' + phase + '.gz')).strip() for phase in ['before', 'after']] == ['tsc', 'tsc']
        outcomes.append(dict(**key, status='complete', controller_rc=rc, functions=s['functions'],
                             errors=s['errors'], entry_checks=len(bs), image_sha256=command['image_sha256']))
        for r in rows(root / 'checks.csv.gz'):
            assert r['passed'] == '1', (root, r)
            if not r['check'].startswith('read-native'):
                checks.append(dict(**key, **r))
        checks.append(dict(**key, check='entry-byte-matches', result=len(bs), expected=len(bs), passed='1'))
        switch = rows(root / 'switch.csv.gz')
        requests.extend(dict(**key, **r) for r in switch)
        windows = [(int(r['begin_ns']), int(r['end_ns'])) for r in switch if r['step'].startswith('loaded-switch-')]
        intervals = defaultdict(list)
        for r in rows(root / 'heartbeat.csv.gz'):
            end = int(r['actual_ns']); begin = end - int(r['gap_ns'])
            intervals['overlaps-switch' if any(begin < hi and end >= lo for lo, hi in windows)
                      else 'outside-switch'].append(int(r['gap_ns']))
        for window, values in intervals.items():
            gaps.append(dict(**key, window=window, samples=len(values), median_ns=median(values),
                             p99_ns=percentile(values, .99), maximum_ns=max(values)))
        for r in rows(root / 'workloads.csv.gz'):
            assert r['rc'] == '0'
            work.append(dict(**key, **r))
            outputs[r['workload']].add(text(root / ('work-' + r['sequence'] + '-' + r['workload'] + '.log.gz')))
            sample_key = dict(**key, sequence=r['sequence'], version=r['version'])
            if r['workload'] == 'memory-mappings':
                rs = rows(root / ('extra-' + r['sequence'] + '-memory.csv.gz'))
                assert len(rs) == 1 and rs[0]['fork_cow_checks'] == '1'
                memory.append(dict(**sample_key, **rs[0]))
            if r['workload'] == 'threaded-memory':
                for item in rows(root / ('thread-' + r['sequence'] + '-threads.csv.gz')):
                    assert item['failed_workers'] == item['remaining_vmas'] == '0' and item['online_cpus'] == '4'
                    assert int(item['completed_pairs']) == int(item['threads']) * int(item['rounds_per_thread'])
                    threads.append(dict(**sample_key, **item))
            if r['workload'] == 'memory-resources':
                for item in rows(root / ('resource-' + r['sequence'] + '-resources.csv.gz')):
                    assert item['remaining_vmas'] == item['failed_pairs'] == '0' and item['restored_map_limit'] == '65530'
                    resources.append(dict(**sample_key, **item))
        observer = rows(root / 'observer-misses.csv.gz')
        misses.append(dict(**key, programs=len(observer), recursion_misses=sum(int(r['recursion_misses']) for r in observer)))
        if not s['native']:
            fault = text(root / 'faulty-replacement.verifier.gz')
            reason = 'scalar-memory-access' if "invalid mem access 'scalar'" in fault else 'stale-image-BTF'
            assert reason == 'scalar-memory-access' or 'is not a function' in fault
            checks.append(dict(**key, check='faulty-refusal-' + reason, result=1, expected=1, passed='1'))
            for version, label in [('1', 'first'), ('2', 'second')]:
                stem = 'is_mergeable_anon_vma-' + label
                export = next(r for r in rows(root / (stem + '.exports.csv.gz')) if r['function'] == 'is_mergeable_anon_vma')
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', text(root / (stem + '.verifier.gz')))
                assert match
                admissions.append(dict(**key, version=version, root_jit_bytes=export['jit_bytes'],
                                       processed_instructions=match[1], instruction_limit=match[2]))
        if (root / 'live-refusal.csv.gz').exists():
            for r in rows(root / 'live-refusal.csv.gz'):
                assert int(r['admission_rc']) < 0 and r['entry_matched'] == '1'
                assert r['reported_state'] == r['active_version'] and r['before_work_rc'] == r['after_work_rc'] == '0'
                assert r['counter_rc'] == '0' and int(r['after_window_calls']) > 0
                fault = text(root / ('live-faulty-' + r['active_version'] + '-' + r['attempt'] + '.verifier.gz'))
                reason = 'scalar-memory-access' if "invalid mem access 'scalar'" in fault else 'stale-image-BTF'
                assert reason == 'scalar-memory-access' or 'is not a function' in fault
                refusals.append(dict(**key, refusal_reason=reason, **r))
        if group == 'coverage':
            attached = rows(root / 'count-attachments.csv.gz')
            assert len(attached) == s['functions'] * (1 if s['native'] else 2) and all(r['rc'] == '0' for r in attached)
            attachments.extend(dict(**key, **r) for r in attached)
            for r in rows(root / 'hits.csv.gz'):
                name = r['function']; label = labels[name]
                if name not in entries:
                    entries[name] = dict(function=name, module=label['module'], newly_linked=label['newly_linked'],
                                         canonical_BusyBox_member=label['canonical_BusyBox_member'],
                                         observed_in_ev267=int(name in previous), native_fixed_calls=0,
                                         first_fixed_calls=0, second_fixed_calls=0)
                which = 'native' if s['native'] else 'first' if r['version'] == '1' else 'second'
                if r['phase'] == '2':
                    entries[name][which + '_fixed_calls'] += int(r['entries'])
    for job, bodies in outputs.items():
        assert len(bodies) == 1, (job, 'fixed output differs')
    modules = []
    for module in sorted({r['module'] for r in entries.values()}):
        rs = [r for r in entries.values() if r['module'] == module]
        observed = lambda r: r['first_fixed_calls'] + r['second_fixed_calls'] > 0
        modules.append(dict(module=module, installed=len(rs), canonical_members=sum(r['canonical_BusyBox_member'] == 'True' for r in rs),
                            native_observed=sum(r['native_fixed_calls'] > 0 for r in rs), compiled_observed=sum(map(observed, rs)),
                            new_compiled_observed=sum(observed(r) and not r['observed_in_ev267'] for r in rs)))
    benefit, ratios, thread_summary = [], [], []
    for group in sorted({r['group'] for r in memory}):
        rs = [r for r in memory if r['group'] == group]
        v = {version: [float(r['ns_per_pair']) for r in rs if r['version'] == version] for version in ['0', '1', '2']}
        benefit.append(dict(group=group, native_samples=len(v['0']), original_samples=len(v['1']), revised_samples=len(v['2']),
                            native_ns_per_pair=median(v['0']), original_ns_per_pair=median(v['1']), revised_ns_per_pair=median(v['2']),
                            revised_over_original=median(v['2']) / median(v['1']) if v['1'] and v['2'] else ''))
        for job in sorted({r['workload'] for r in work if r['group'] == group}):
            jobs = [r for r in work if r['group'] == group and r['workload'] == job]
            base = [int(r['duration_ns']) for r in jobs if r['version'] == '0']
            for version in ['1', '2']:
                values = [int(r['duration_ns']) for r in jobs if r['version'] == version]
                if base and values:
                    ratios.append(dict(group=group, workload=job, version=version, native_samples=len(base), compiled_samples=len(values),
                                       native_median_ns=median(base), compiled_median_ns=median(values), compiled_over_native=median(values) / median(base)))
        for count in sorted({int(r['threads']) for r in threads if r['group'] == group}):
            item = dict(group=group, threads=count)
            for version, name in [('0', 'native'), ('1', 'original'), ('2', 'revised')]:
                ts = [r for r in threads if r['group'] == group and int(r['threads']) == count and r['version'] == version]
                item[name + '_samples'] = len(ts)
                for field in ['ns_per_pair', 'vmas_before', 'vmas_after', 'total_before', 'total_after']:
                    item[name + '_' + field] = median([float(r[field]) for r in ts])
            thread_summary.append(item)
    for name, data in [('coverage/integration-entries.csv', list(entries.values())), ('coverage/integration-modules.csv', modules),
                       ('coverage/integration-attachments.csv', attachments), ('coverage/integration-misses.csv', misses),
                       ('overhead/integration-workloads.csv', work), ('overhead/integration-ratios.csv', ratios),
                       ('switching/integration-requests.csv', requests), ('switching/integration-loads.csv', loads),
                       ('switching/integration-disruption.csv', gaps), ('safety/integration-completions.csv', outcomes),
                       ('safety/integration-checks.csv', checks), ('safety/integration-admissions.csv', admissions),
                       ('safety/integration-refusals.csv', refusals), ('usefulness/integration-memory.csv', memory),
                       ('usefulness/integration-benefit.csv', benefit), ('usefulness/integration-threads.csv', threads),
                       ('usefulness/integration-thread-summary.csv', thread_summary), ('usefulness/integration-resources.csv', resources)]:
        write(HERE / name, data)
    print(json.dumps(dict(outcomes=outcomes, workloads=len(work), entry_checks=sum(r['entry_checks'] for r in outcomes),
                          modules=modules, benefit=benefit, resources=len(resources), refusals=len(refusals)), indent=2))


if __name__ == '__main__':
    main()
