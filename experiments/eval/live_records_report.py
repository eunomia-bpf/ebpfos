#!/usr/bin/env python3
"""Extract one-process record updates, stream overlap and code-only rollback."""
import argparse, json, re
from collections import defaultdict
from pathlib import Path
from budget_report import text, rows, write, median, percentile

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--prefix', default='live-record', help='name this result without replacing earlier extracts')
    p.add_argument('--after-refusal', action='store_true', help='include two extra transactions and batches before any healthy publication')
    args = p.parse_args(); raw = args.raw
    labels = {r['function']: r for r in rows(raw / 'cohort-labels.csv.gz')}
    complete, checks, work, loads, requests, gaps, events, refusals, calls, misses = [], [], [], [], [], [], [], [], [], []
    admissions, streams, overlap, sample_stats, batches, recovery, entries = [], [], [], [], [], [], {}
    summaries = []
    hashes, outputs = defaultdict(set), defaultdict(set)
    for command_path in sorted(raw.rglob('*-command.json.gz')):
        arm = command_path.name.removesuffix('-command.json.gz'); root = command_path.parent / arm
        key = dict(group=str(command_path.parent.relative_to(raw)), arm=arm)
        command = json.loads(text(command_path)); rcfile = root / 'controller.rc.gz'
        if not rcfile.exists():
            complete.append(dict(**key, status='incomplete', controller_rc='', functions='', errors='', entry_checks=0, image_sha256=command['image_sha256'])); continue
        rc = int(text(rcfile)); summary = root / 'summary.json.gz'
        if not summary.exists():
            complete.append(dict(**key, status='setup-failed', controller_rc=rc, functions='', errors='', entry_checks=0, image_sha256=command['image_sha256'])); continue
        s = json.loads(text(summary)); assert rc == s['errors'] == 0, (root, s)
        assert [text(root / ('clock-' + phase + '.gz')).strip() for phase in ['before', 'after']] == ['tsc', 'tsc']
        bs = rows(root / 'entry-bytes.csv.gz'); assert all(r['matched'] == '1' for r in bs)
        complete.append(dict(**key, status='complete', controller_rc=rc, functions=s['functions'], errors=s['errors'], entry_checks=len(bs), image_sha256=command['image_sha256']))
        for r in rows(root / 'checks.csv.gz'):
            assert r['passed'] == '1', (root, r)
            if not r['check'].startswith('read-native'): checks.append(dict(**key, **r))
        checks.append(dict(**key, check='entry-byte-matches', result=len(bs), expected=len(bs), passed='1'))
        loads.extend(dict(**key, **r) for r in rows(root / 'loads.csv.gz'))
        switch = rows(root / 'switch.csv.gz'); requests.extend(dict(**key, **r) for r in switch)
        loaded = [r for r in switch if r['step'].startswith('loaded-switch-')]
        transitions = [r for r in loaded if r['from'] != r['to']]
        if loaded:
            durations = [int(r['duration_ns']) for r in transitions]
            summaries.append(dict(**key, loaded_requests=len(loaded), version_changes=len(transitions), unchanged_requests=len(loaded)-len(transitions), changed_median_ns=median(durations), changed_minimum_ns=min(durations) if durations else '', changed_maximum_ns=max(durations) if durations else ''))
        windows = [(int(r['begin_ns']), int(r['end_ns'])) for r in loaded]
        intersects = lambda begin, end: any(begin < hi and end >= lo for lo, hi in windows)
        intervals = defaultdict(list)
        for r in rows(root / 'heartbeat.csv.gz'):
            end = int(r['actual_ns']); begin = end - int(r['gap_ns'])
            intervals['overlaps-switch' if intersects(begin, end) else 'outside-switch'].append(int(r['gap_ns']))
        for window, values in intervals.items(): gaps.append(dict(**key, window=window, samples=len(values), median_ns=median(values), p99_ns=percentile(values, .99), maximum_ns=max(values)))
        for r in rows(root / 'workloads.csv.gz'):
            assert r['rc'] == '0'; work.append(dict(**key, **r)); outputs[r['workload']].add(text(root / ('work-' + r['sequence'] + '-' + r['workload'] + '.log.gz')))
        observer = rows(root / 'observer-misses.csv.gz'); misses.append(dict(**key, programs=len(observer), recursion_misses=sum(int(r['recursion_misses']) for r in observer)))
        if not s['native']:
            assert "invalid mem access 'scalar'" in text(root / 'faulty-replacement.verifier.gz')
            for version, label in [('1', 'first'), ('2', 'second')]:
                stem = 'is_mergeable_anon_vma-' + label
                export = next(r for r in rows(root / (stem + '.exports.csv.gz')) if r['function'] == 'is_mergeable_anon_vma')
                match = re.search(r'processed (\d+) insns \(limit (\d+)\)', text(root / (stem + '.verifier.gz'))); assert match
                admissions.append(dict(**key, version=version, root_jit_bytes=export['jit_bytes'], processed_instructions=match[1], instruction_limit=match[2]))
        es = rows(root / 'live-records.csv.gz'); events.extend(dict(**key, **r) for r in es)
        assert len({r['pid'] for r in es}) == len({r['arena'] for r in es}) == 1
        assert all(r['data_ok'] == '1' and int(r['vmas']) >= 0 for r in es)
        for r in es: hashes[r['label'], r['sequence']].add((r['transactions'], r['snapshots'], r['checksum']))
        final = es[-1]; assert final['label'] == 'cleanup' and final['remaining'] == '0'
        assert int(final['transactions']) == 1163271 + (32770 if args.after_refusal else 0)
        assert int(final['snapshots']) == 119 + (34 if args.after_refusal else 0)
        stream = next(r for r in es if r['label'] == 'stream-done'); begin = int(stream['begin_ns']); end = int(stream['end_ns'])
        assert stream['transactions'] == '1048576'
        blocks = rows(root / 'live-records-blocks.csv.gz'); assert len(blocks) == 16384
        assert sum(int(r['transaction_count']) for r in blocks) == 1048576
        for r in blocks:
            assert int(r['maximum_ns']) == int(r['maximum_end_ns']) - int(r['maximum_begin_ns'])
            assert int(r['sample_ns']) == int(r['sample_end_ns']) - int(r['sample_begin_ns'])
            assert int(r['maximum_ns']) <= int(r['transaction_total_ns'])
        streams.append(dict(**key, transactions=1048576, duration_ns=end-begin, ns_per_transaction=(end-begin)/1048576, sampled_transactions=len(blocks), maximum_transaction_ns=max(int(r['maximum_ns']) for r in blocks), loaded_requests=len(loaded), version_changes=len(transitions), fully_spanned_requests=sum(begin < int(r['begin_ns']) and end > int(r['end_ns']) for r in loaded)))
        samples = defaultdict(list)
        for r in blocks: samples['overlaps-switch' if intersects(int(r['sample_begin_ns']), int(r['sample_end_ns'])) else 'outside-switch'].append(int(r['sample_ns']))
        for window, values in samples.items(): sample_stats.append(dict(**key, window=window, systematic_sampling_period=64, samples=len(values), median_ns=median(values), p99_ns=percentile(values, .99), maximum_sample_ns=max(values)))
        for request in loaded:
            lo, hi = int(request['begin_ns']), int(request['end_ns'])
            peaks = [int(r['maximum_ns']) for r in blocks if int(r['maximum_begin_ns']) < hi and int(r['maximum_end_ns']) >= lo]
            overlap.append(dict(**key, step=request['step'], version_changed=int(request['from'] != request['to']), duration_ns=request['duration_ns'], stream_fully_spans_request=int(begin < lo and end > hi), recorded_block_peaks_overlapping=len(peaks), maximum_recorded_overlap_peak_ns=max(peaks) if peaks else ''))
        for r in es:
            if r['label'] == 'batch': batches.append(dict(**key, **r, batch_transactions=16384, ns_per_transaction=(int(r['end_ns'])-int(r['begin_ns']))/16384))
        opened = next(r for r in es if r['label'] == 'rollback-opened'); restored = next(r for r in es if r['label'] == 'after-code-rollback'); committed = next(r for r in es if r['label'] == 'native-committed')
        assert opened['checksum'] == restored['checksum'] and opened['transactions'] == restored['transactions']
        assert restored['active_version'] == committed['active_version'] == '0'
        recovery.append(dict(**key, before_code_action_vmas=opened['vmas'], after_code_action_vmas=restored['vmas'], after_native_commit_vmas=committed['vmas'], native_commit_transaction_ns=committed['transaction_ns'], native_commit_wait_ns=committed['wait_ns'], final_vmas=final['vmas'], final_transactions=final['transactions'], final_snapshots=final['snapshots']))
        for r in rows(root / 'live-records-refusals.csv.gz'):
            assert int(r['admission_rc']) < 0 and r['entry_matched'] == '1' and r['active_version'] == r['reported_state']
            assert "invalid mem access 'scalar'" in text(root / ('live-records-faulty-' + r['sequence'] + '.verifier.gz'))
            refusals.append(dict(**key, **r))
        if key['group'] == 'coverage':
            attached = rows(root / 'count-attachments.csv.gz'); assert len(attached) == s['functions'] * (1 if s['native'] else 2) and all(r['rc'] == '0' for r in attached)
            cs = rows(root / 'live-records-calls.csv.gz'); assert len(cs) == (9 if args.after_refusal else 7) * s['functions'] * (1 if s['native'] else 2)
            for r in cs:
                assert r['lookup_rc'] == '0' and int(r['after']) - int(r['before']) == int(r['calls']) >= 0
                name = r['function']; label = labels[name]
                if name not in entries: entries[name] = dict(function=name, module=label['module'], canonical_BusyBox_member=label['canonical_BusyBox_member'], native_batch_calls=0, first_batch_calls=0, second_batch_calls=0)
                if r['sequence'] != '6':
                    which = 'native' if s['native'] else 'first' if r['observed_version'] == '1' else 'second'
                    entries[name][which + '_batch_calls'] += int(r['calls'])
                if int(r['calls']) or name == 'is_mergeable_anon_vma': calls.append(dict(**key, **r))
    for job, values in outputs.items(): assert len(values) == 1, (job, 'fixed output differs')
    for phase, values in hashes.items(): assert len(values) == 1, (phase, 'persistent record state differs')
    benefit = []
    for group in sorted({r['group'] for r in batches}):
        rs = [r for r in batches if r['group'] == group]; item = dict(group=group)
        for arm, requested, label in [('native', '1', 'native_first'), ('native', '2', 'native_second'), ('compiled', '1', 'original'), ('compiled', '2', 'revised'), ('compiled', '0', 'restored')]:
            vs = [r for r in rs if r['arm'].startswith(arm) and r['requested_version'] == requested]
            item[label + '_samples'] = len(vs); item[label + '_ns_per_transaction'] = median([r['ns_per_transaction'] for r in vs]); item[label + '_vmas'] = median([int(r['vmas']) for r in vs])
        item['revised_over_original'] = item['revised_ns_per_transaction'] / item['original_ns_per_transaction'] if item['original_samples'] and item['revised_samples'] else ''
        benefit.append(item)
    ratios = []
    for group, job in sorted({(r['group'], r['workload']) for r in work}):
        rs = [r for r in work if r['group'] == group and r['workload'] == job]
        base = [int(r['duration_ns']) for r in rs if r['version'] == '0']
        for version in ['1', '2']:
            values = [int(r['duration_ns']) for r in rs if r['version'] == version]
            if base and values: ratios.append(dict(group=group, workload=job, version=version, native_samples=len(base), compiled_samples=len(values), native_median_ns=median(base), compiled_median_ns=median(values), compiled_over_native=median(values) / median(base)))
    modules = []
    for module in sorted({r['module'] for r in entries.values()}):
        rs = [r for r in entries.values() if r['module'] == module]
        modules.append(dict(module=module, installed=len(rs), native_batch_observed=sum(r['native_batch_calls'] > 0 for r in rs), compiled_batch_observed=sum(r['first_batch_calls'] + r['second_batch_calls'] > 0 for r in rs)))
    for name, data in [('usefulness/live-record-events.csv', events), ('usefulness/live-record-batches.csv', batches), ('usefulness/live-record-benefit.csv', benefit), ('safety/live-record-completions.csv', complete), ('safety/live-record-checks.csv', checks), ('safety/live-record-admissions.csv', admissions), ('safety/live-record-refusals.csv', refusals), ('safety/live-record-recovery.csv', recovery), ('coverage/live-record-entries.csv', list(entries.values())), ('coverage/live-record-modules.csv', modules), ('coverage/live-record-calls.csv', calls), ('coverage/live-record-misses.csv', misses), ('overhead/live-record-workloads.csv', work), ('overhead/live-record-ratios.csv', ratios), ('overhead/live-record-streams.csv', streams), ('overhead/live-record-samples.csv', sample_stats), ('switching/live-record-requests.csv', requests), ('switching/live-record-summary.csv', summaries), ('switching/live-record-loads.csv', loads), ('switching/live-record-overlap.csv', overlap), ('switching/live-record-disruption.csv', gaps)]: write(HERE / name.replace('live-record-', args.prefix + '-'), data)
    print(json.dumps(dict(outcomes=complete, fixed_jobs=len(work), record_transactions=sum(int(r['final_transactions']) for r in recovery), snapshots=sum(int(r['final_snapshots']) for r in recovery), entry_checks=sum(r['entry_checks'] for r in complete), streams=streams, benefit=benefit, recovery=recovery, modules=modules, active_refusals=len(refusals)), indent=2))


if __name__ == '__main__':
    main()
