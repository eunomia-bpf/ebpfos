#!/usr/bin/env python3
"""Report protected-record work, fork snapshots, lifetime costs and source calls."""
import argparse, json, re
from collections import defaultdict
from pathlib import Path
from budget_report import text, rows, write, median, percentile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    labels = {r['function']: r for r in rows(raw / 'cohort-labels.csv.gz')}
    complete, checks, loads, requests, gaps, jobs, samples, admissions, misses, calls = [], [], [], [], [], [], [], [], [], []
    entries, outputs, hashes = {}, defaultdict(set), defaultdict(set)
    for command_path in sorted(raw.rglob('*-command.json.gz')):
        arm = command_path.name.removesuffix('-command.json.gz'); root = command_path.parent / arm
        key = dict(group=str(command_path.parent.relative_to(raw)), arm=arm)
        command = json.loads(text(command_path)); rcfile = root / 'controller.rc.gz'
        if not rcfile.exists():
            complete.append(dict(**key, status='incomplete', controller_rc='', functions='', errors='', entry_checks=0, image_sha256=command['image_sha256']))
            continue
        rc = int(text(rcfile)); summary = root / 'summary.json.gz'
        if not summary.exists():
            complete.append(dict(**key, status='setup-failed', controller_rc=rc, functions='', errors='', entry_checks=0, image_sha256=command['image_sha256']))
            continue
        s = json.loads(text(summary)); assert rc == s['errors'] == 0, (root, s)
        assert [text(root / ('clock-' + phase + '.gz')).strip() for phase in ['before', 'after']] == ['tsc', 'tsc']
        bs = rows(root / 'entry-bytes.csv.gz'); assert all(r['matched'] == '1' for r in bs)
        complete.append(dict(**key, status='complete', controller_rc=rc, functions=s['functions'], errors=s['errors'], entry_checks=len(bs), image_sha256=command['image_sha256']))
        for r in rows(root / 'checks.csv.gz'):
            assert r['passed'] == '1', (root, r)
            if not r['check'].startswith('read-native'):
                checks.append(dict(**key, **r))
        checks.append(dict(**key, check='entry-byte-matches', result=len(bs), expected=len(bs), passed='1'))
        loads.extend(dict(**key, **r) for r in rows(root / 'loads.csv.gz'))
        switch = rows(root / 'switch.csv.gz'); requests.extend(dict(**key, **r) for r in switch)
        windows = [(int(r['begin_ns']), int(r['end_ns'])) for r in switch if r['step'].startswith('loaded-switch-')]
        intervals = defaultdict(list)
        for r in rows(root / 'heartbeat.csv.gz'):
            end = int(r['actual_ns']); begin = end - int(r['gap_ns'])
            intervals['overlaps-switch' if any(begin < hi and end >= lo for lo, hi in windows) else 'outside-switch'].append(int(r['gap_ns']))
        for window, values in intervals.items():
            gaps.append(dict(**key, window=window, samples=len(values), median_ns=median(values), p99_ns=percentile(values, .99), maximum_ns=max(values)))
        for r in rows(root / 'workloads.csv.gz'):
            assert r['rc'] == '0'; jobs.append(dict(**key, **r))
            outputs[r['workload']].add(text(root / ('work-' + r['sequence'] + '-' + r['workload'] + '.log.gz')))
            if r['workload'] == 'protected-records':
                rs = rows(root / ('records-' + r['sequence'] + '-records.csv.gz')); assert len(rs) == 6
                for item in rs:
                    assert item['transactions'] == '16384' and item['mprotect_calls'] == '32768'
                    assert item['remaining_vmas'] == '0'
                    assert int(item['snapshots']) == (16 if item['snapshot_interval'] == '1024' else 0)
                    assert int(item['snapshot_ns']) <= int(item['work_ns']) < int(item['total_ns'])
                    assert int(item['vmas_before']) >= 1 and int(item['vmas_after']) >= 1
                    hashes[item['words_per_transaction'], item['snapshot_interval']].add(item['checksum'])
                    samples.append(dict(**key, sequence=r['sequence'], version=r['version'], **item))
        observer = rows(root / 'observer-misses.csv.gz')
        misses.append(dict(**key, programs=len(observer), recursion_misses=sum(int(r['recursion_misses']) for r in observer)))
        if not s['native']:
            assert "invalid mem access 'scalar'" in text(root / 'faulty-replacement.verifier.gz')
            for version, label in [('1', 'first'), ('2', 'second')]:
                stem = 'is_mergeable_anon_vma-' + label
                export = next(r for r in rows(root / (stem + '.exports.csv.gz')) if r['function'] == 'is_mergeable_anon_vma')
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', text(root / (stem + '.verifier.gz'))); assert match
                admissions.append(dict(**key, version=version, root_jit_bytes=export['jit_bytes'], processed_instructions=match[1], instruction_limit=match[2]))
        if key['group'] == 'coverage':
            attached = rows(root / 'count-attachments.csv.gz')
            assert len(attached) == s['functions'] * (1 if s['native'] else 2) and all(r['rc'] == '0' for r in attached)
            cs = rows(root / 'workload-calls.csv.gz'); assert len(cs) == 8 * s['functions']
            for r in cs:
                assert r['lookup_rc'] == '0' and int(r['after']) - int(r['before']) == int(r['calls']) >= 0
                name = r['function']; label = labels[name]
                if name not in entries:
                    entries[name] = dict(function=name, module=label['module'], canonical_BusyBox_member=label['canonical_BusyBox_member'], native_record_calls=0, first_record_calls=0, second_record_calls=0)
                which = 'native' if s['native'] else 'first' if r['version'] == '1' else 'second'
                entries[name][which + '_record_calls'] += int(r['calls'])
                if int(r['calls']):
                    calls.append(dict(**key, **r))
            predicate = [r for r in cs if r['function'] == 'is_mergeable_anon_vma']
            assert len(predicate) == 8 and all(int(r['calls']) > 0 for r in predicate)
    for job, bodies in outputs.items():
        assert len(bodies) == 1, (job, 'fixed output differs')
    for case, values in hashes.items():
        assert len(values) == 1, (case, 'record checksum differs')
    benefit = []
    for group, words, interval in sorted({(r['group'], int(r['words_per_transaction']), int(r['snapshot_interval'])) for r in samples}):
        rs = [r for r in samples if r['group'] == group and int(r['words_per_transaction']) == words and int(r['snapshot_interval']) == interval]
        item = dict(group=group, words_per_transaction=words, snapshot_interval=interval)
        for version, name in [('0', 'native'), ('1', 'original'), ('2', 'revised')]:
            vs = [r for r in rs if r['version'] == version]; item[name + '_samples'] = len(vs)
            for field in ['setup_ns', 'work_ns_per_transaction', 'snapshot_ns', 'teardown_ns', 'total_ns_per_transaction', 'vmas_after']:
                item[name + '_' + field] = median([float(r[field]) for r in vs])
        item['revised_over_original_total'] = item['revised_total_ns_per_transaction'] / item['original_total_ns_per_transaction'] if item['original_samples'] and item['revised_samples'] else ''
        benefit.append(item)
    ratios = []
    for group, job in sorted({(r['group'], r['workload']) for r in jobs}):
        rs = [r for r in jobs if r['group'] == group and r['workload'] == job]
        base = [int(r['duration_ns']) for r in rs if r['version'] == '0']
        for version in ['1', '2']:
            values = [int(r['duration_ns']) for r in rs if r['version'] == version]
            if base and values:
                ratios.append(dict(group=group, workload=job, version=version, native_samples=len(base), compiled_samples=len(values), native_median_ns=median(base), compiled_median_ns=median(values), compiled_over_native=median(values) / median(base)))
    modules = []
    for module in sorted({r['module'] for r in entries.values()}):
        rs = [r for r in entries.values() if r['module'] == module]
        modules.append(dict(module=module, installed=len(rs), native_record_observed=sum(r['native_record_calls'] > 0 for r in rs), compiled_record_observed=sum(r['first_record_calls'] + r['second_record_calls'] > 0 for r in rs)))
    for name, data in [('usefulness/records-samples.csv', samples), ('usefulness/records-benefit.csv', benefit), ('overhead/records-workloads.csv', jobs), ('overhead/records-ratios.csv', ratios), ('coverage/records-entries.csv', list(entries.values())), ('coverage/records-modules.csv', modules), ('coverage/records-job-calls.csv', calls), ('coverage/records-misses.csv', misses), ('switching/records-requests.csv', requests), ('switching/records-loads.csv', loads), ('switching/records-disruption.csv', gaps), ('safety/records-completions.csv', complete), ('safety/records-checks.csv', checks), ('safety/records-admissions.csv', admissions)]:
        write(HERE / name, data)
    print(json.dumps(dict(outcomes=complete, workloads=len(jobs), cases=len(samples), snapshots=sum(int(r['snapshots']) for r in samples), transactions=sum(int(r['transactions']) for r in samples), entry_checks=sum(r['entry_checks'] for r in complete), modules=modules, benefit=benefit), indent=2))


if __name__ == '__main__':
    main()
