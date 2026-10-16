#!/usr/bin/env python3
"""Report matched native-policy images and the verified live memory variants."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from budget_report import text, rows, write, median, percentile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args(); raw = args.raw
    complete, checks, jobs, samples, loads, requests, admissions, counters, misses, gaps = [], [], [], [], [], [], [], [], [], []
    checksums, outputs = defaultdict(set), defaultdict(set)
    entries = {}
    labels = {r['function']: r for r in rows(raw/'cohort-labels.csv.gz')}
    for path in sorted(raw.rglob('*-method.json.gz')):
        method = json.loads(text(path)); case = method['case']; root = path.parent/case
        native = method['mode'] == 'native'
        image_build = method.get('image_build', 'relinked' if native else 'retained')
        key = dict(group=str(path.parent.relative_to(raw)), case=case, execution=method['mode'], image_build=image_build, image_policy=method['native_policy'], observation=method['observation'])
        rc = int(text(root/'controller.rc.gz')); summary = json.loads(text(root/'summary.json.gz'))
        assert rc == summary['errors'] == 0, (root, summary)
        assert [text(root/('clock-'+phase+'.gz')).strip() for phase in ['before', 'after']] == ['tsc', 'tsc']
        command = json.loads(text(path.with_name(case+'-command.json.gz')))
        bs = rows(root/'entry-bytes.csv.gz'); assert all(r['matched'] == '1' for r in bs)
        complete.append(dict(**key, controller_rc=rc, errors=summary['errors'], candidate_names=summary['functions'], installed_entries=0 if native else summary['functions'], entry_checks=len(bs), image_sha256=command['image_sha256']))
        for r in rows(root/'checks.csv.gz'):
            assert r['passed'] == '1', (root, r)
            if not r['check'].startswith('read-native'): checks.append(dict(**key, **r))
        for r in rows(root/'workloads.csv.gz'):
            assert r['rc'] == '0'
            policy = method['native_policy'] if native else 'original' if r['version'] == '1' else 'revised'
            jobs.append(dict(**key, policy=policy, **r))
            outputs[r['workload']].add(text(root/('work-'+r['sequence']+'-'+r['workload']+'.log.gz')))
            if r['workload'] != 'protected-records': continue
            rs = rows(root/('records-'+r['sequence']+'-records.csv.gz')); assert len(rs) == 6
            for sample in rs:
                assert sample['transactions'] == '16384' and sample['mprotect_calls'] == '32768'
                assert sample['remaining_vmas'] == '0'
                assert int(sample['snapshots']) == (16 if sample['snapshot_interval'] == '1024' else 0)
                assert int(sample['snapshot_ns']) <= int(sample['work_ns']) < int(sample['total_ns'])
                assert sample['vmas_before'] == '3' and sample['vmas_after'] == ('3' if policy == 'original' else '5')
                checksums[sample['words_per_transaction'], sample['snapshot_interval']].add(sample['checksum'])
                samples.append(dict(**key, policy=policy, sequence=r['sequence'], **sample))
        if not native:
            assert "invalid mem access 'scalar'" in text(root/'faulty-replacement.verifier.gz')
            for version, label in [('1', 'first'), ('2', 'second')]:
                stem = 'is_mergeable_anon_vma-'+label
                export = next(r for r in rows(root/(stem+'.exports.csv.gz')) if r['function'] == 'is_mergeable_anon_vma')
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', text(root/(stem+'.verifier.gz'))); assert match
                admissions.append(dict(**key, version=version, processed_instructions=match[1], instruction_limit=match[2], root_jit_bytes=export['jit_bytes']))
        if method['observation'] == 'counted':
            attached = rows(root/'count-attachments.csv.gz')
            assert len(attached) == summary['functions']*(1 if native else 2) and all(r['rc'] == '0' for r in attached)
            for r in rows(root/'workload-calls.csv.gz'):
                assert r['lookup_rc'] == '0' and int(r['after'])-int(r['before']) == int(r['calls']) >= 0
                policy = method['native_policy'] if native else 'original' if r['version'] == '1' else 'revised'
                if int(r['calls']) or r['function'] == 'is_mergeable_anon_vma': counters.append(dict(**key, policy=policy, **r))
                name = r['function']; label = labels[name]
                if name not in entries: entries[name] = dict(function=name, module=label['module'], canonical_BusyBox_member=label['canonical_BusyBox_member'], native_original_calls='', native_revised_calls='', compiled_original_calls=0, compiled_revised_calls=0)
                field = method['mode']+'_'+policy+'_calls'; entries[name][field] = int(entries[name][field] or 0)+int(r['calls'])
        observer = rows(root/'observer-misses.csv.gz')
        misses.append(dict(**key, observer_programs=len(observer), recursion_misses=sum(int(r['recursion_misses']) for r in observer)))
        loads.extend(dict(**key, **r) for r in rows(root/'loads.csv.gz'))
        switched = rows(root/'switch.csv.gz'); requests.extend(dict(**key, **r) for r in switched)
        windows = [(int(r['begin_ns']), int(r['end_ns'])) for r in switched if r['step'].startswith('loaded-switch-')]
        buckets = defaultdict(list)
        for r in rows(root/'heartbeat.csv.gz'):
            end = int(r['actual_ns']); begin = end-int(r['gap_ns'])
            buckets['overlaps-switch' if any(begin < hi and end >= lo for lo, hi in windows) else 'outside-switch'].append(int(r['gap_ns']))
        for window, values in buckets.items(): gaps.append(dict(**key, window=window, samples=len(values), median_ns=median(values), p99_ns=percentile(values,.99), maximum_ns=max(values)))
    for name, values in outputs.items(): assert len(values) == 1, (name, 'fixed output differs')
    for case, values in checksums.items(): assert len(values) == 1, (case, 'record data differs')
    benefit = []
    for group, words, interval in sorted({(r['group'], r['words_per_transaction'], r['snapshot_interval']) for r in samples}):
        selected = [r for r in samples if (r['group'], r['words_per_transaction'], r['snapshot_interval']) == (group, words, interval)]
        item = dict(group=group, words_per_transaction=words, snapshot_interval=interval)
        for execution in ['native', 'compiled']:
            for policy in ['original', 'revised']:
                values = [r for r in selected if r['execution'] == execution and r['policy'] == policy and (execution != 'native' or r['image_build'] == 'relinked')]; prefix = execution+'_'+policy
                item[prefix+'_samples'] = len(values)
                for metric in ['work_ns_per_transaction','total_ns_per_transaction','vmas_after']:
                    item[prefix+'_'+metric] = median([float(r[metric]) for r in values])
            old, new = item[execution+'_original_total_ns_per_transaction'], item[execution+'_revised_total_ns_per_transaction']
            item[execution+'_revised_over_original'] = new/old if old and new else ''
        for policy in ['original','revised']:
            base, value = item['native_'+policy+'_total_ns_per_transaction'], item['compiled_'+policy+'_total_ns_per_transaction']
            item['compiled_over_native_'+policy] = value/base if base and value else ''
        baseline = [r for r in selected if r['case'] == 'native-base-plain']
        item['native_base_samples'] = len(baseline)
        item['native_base_total_ns_per_transaction'] = median([float(r['total_ns_per_transaction']) for r in baseline])
        for policy in ['original','revised']:
            base, value = item['native_base_total_ns_per_transaction'], item['compiled_'+policy+'_total_ns_per_transaction']
            item['compiled_'+policy+'_over_native_base'] = value/base if base and value else ''
        benefit.append(item)
    ratios = []
    for group, job in sorted({(r['group'], r['workload']) for r in jobs}):
        rs = [r for r in jobs if r['group'] == group and r['workload'] == job]; item = dict(group=group, workload=job)
        for execution in ['native','compiled']:
            for policy in ['original','revised']:
                values = [int(r['duration_ns']) for r in rs if r['execution'] == execution and r['policy'] == policy and (execution != 'native' or r['image_build'] == 'relinked')]
                item[execution+'_'+policy+'_samples'] = len(values); item[execution+'_'+policy+'_median_ns'] = median(values)
        for policy in ['original','revised']:
            base, value = item['native_'+policy+'_median_ns'], item['compiled_'+policy+'_median_ns']
            item['compiled_over_native_'+policy] = value/base if base and value else ''
        baseline = [int(r['duration_ns']) for r in rs if r['case'] == 'native-base-plain']
        item['native_base_samples'] = len(baseline); item['native_base_median_ns'] = median(baseline)
        for policy in ['original','revised']:
            base, value = item['native_base_median_ns'], item['compiled_'+policy+'_median_ns']
            item['compiled_'+policy+'_over_native_base'] = value/base if base and value else ''
        ratios.append(item)
    modules = []
    for module in sorted({r['module'] for r in entries.values()}):
        rs = [r for r in entries.values() if r['module'] == module]
        modules.append(dict(module=module, installed_entries=len(rs), compiled_record_observed=sum(r['compiled_original_calls']+r['compiled_revised_calls']>0 for r in rs), native_selected_names=sum(r['native_original_calls'] != '' or r['native_revised_calls'] != '' for r in rs)))
    for path, data in [('usefulness/native-oracle-samples.csv',samples),('usefulness/native-oracle-benefit.csv',benefit),('overhead/native-oracle-workloads.csv',jobs),('overhead/native-oracle-ratios.csv',ratios),('coverage/native-oracle-entries.csv',list(entries.values())),('coverage/native-oracle-modules.csv',modules),('coverage/native-oracle-calls.csv',counters),('coverage/native-oracle-misses.csv',misses),('safety/native-oracle-completions.csv',complete),('safety/native-oracle-checks.csv',checks),('safety/native-oracle-admissions.csv',admissions),('switching/native-oracle-requests.csv',requests),('switching/native-oracle-loads.csv',loads),('switching/native-oracle-disruption.csv',gaps)]: write(HERE/path,data)
    print(json.dumps(dict(guests=len(complete), fixed_jobs=len(jobs), record_cases=len(samples), transactions=sum(int(r['transactions']) for r in samples), snapshots=sum(int(r['snapshots']) for r in samples), entry_checks=sum(int(r['entry_checks']) for r in complete), modules=modules, benefit=benefit),indent=2))


if __name__ == '__main__': main()
