#!/usr/bin/env python3
"""Extract object-bound inputs, data-removal scans and separate KVM regressions."""
import argparse
import csv
import json
import re
import statistics
from pathlib import Path
from extract_loaded_arrivals import raw, rows
from run_minmax import HERE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--unsafe', type=Path, required=True)
    parser.add_argument('--failed-setup', type=Path, required=True)
    parser.add_argument('--allocator-regression', type=Path, required=True)
    parser.add_argument('--storage-regression', type=Path, required=True)
    parser.add_argument('--to', type=Path, default=HERE)
    args = parser.parse_args()

    def write(suffix, data):
        fields = list(dict.fromkeys(key for row in data for key in row))
        path = args.to / ('data-arrivals-' + suffix + '.csv')
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        if path.stat().st_size > 1000000:
            raise RuntimeError('extract too large: ' + str(path))

    results = [dict(run=args.failed_setup.name, mode='native', diagnostic='queried intentionally closed storage descriptor',
                    control_rc=raw(args.failed_setup / 'native', 'control.rc').strip(),
                    workload_rc=raw(args.failed_setup / 'native', 'workload.rc').strip())]
    programs, verifier, timings, metadata, trace, measurements = [], [], [], [], [], []
    for run in (args.unsafe, args.run, args.allocator_regression, args.storage_regression):
        successful = run != args.unsafe
        storage = run != args.allocator_regression
        arrivals = run != args.storage_regression
        data_removal = run in (args.unsafe, args.run)
        streams = ['cases.csv', 'policy.csv', 'inflight.csv', 'effects.csv', 'effect-verdict.csv']
        streams += ['held-state.csv', 'storage.csv', 'storage-verdict.csv'] if storage else ['migrations.csv', 'migration-verdict.csv']
        if arrivals:
            streams += ['arrivals.csv', 'arrival-verdict.csv']
        if data_removal:
            streams += ['data-scan.csv', 'data-verdict.csv']
        if successful:
            for name in streams:
                if not raw(run / 'native', name) or raw(run / 'native', name) != raw(run / 'compiled', name):
                    raise RuntimeError('missing or different stream: ' + str(run / name))
        for mode in ('native', 'compiled'):
            guest = run / mode
            result = dict(run=run.name, mode=mode, diagnostic='raw reference release omits pending input' if not successful else 'checked data removal' if data_removal else 'previous mode',
                          control_rc=raw(guest, 'control.rc').strip(), workload_rc=raw(guest, 'workload.rc').strip())
            for name, prefix in [('verdict.csv', ''), *[(name, name.split('-')[0] + '_') for name in streams if name.endswith('-verdict.csv')]]:
                record = rows(guest, name)[0]
                if successful and record['failures'] != '0':
                    raise RuntimeError('failed verdict: ' + str(guest / name))
                result.update({(key if prefix == 'storage_' and 'storage' in key else prefix + key): value for key, value in record.items()})
            if successful and (result['control_rc'] != '0' or result['workload_rc'] != '0'):
                raise RuntimeError('failed guest: ' + str(guest))
            result.update({('rows_' + name.removesuffix('.csv')): len(rows(guest, name)) for name in streams if not name.endswith('verdict.csv')})
            results.append(result)
            programs.extend(dict(run=run.name, mode=mode, **row) for row in rows(guest, 'programs.csv'))
            if storage:
                metadata.extend(dict(run=run.name, mode=mode, **row) for row in rows(guest, 'storage-meta.csv'))
            for name in ('timings.csv', 'ordinary.csv', *(['storage-timings.csv'] if storage else [])):
                samples = rows(guest, name)
                timings.extend(dict(run=run.name, mode=mode, table=name, **row) for row in samples)
                for field in samples[0]:
                    if field.endswith('_ns'):
                        values = [int(row[field]) for row in samples]
                        measurements.append(dict(run=run.name, mode=mode, phase=field, table=name, samples=len(values),
                                                 median_ns=statistics.median(values), min_ns=min(values), max_ns=max(values)))
            admission = rows(guest, 'manager-admission.csv')
            for name, error in [('manager-verifier.log', admission[0]['error'] if admission else '')] + [
                    (f'child-{number}-verifier.log', '0') for number in range(int(result['loads']))]:
                text = raw(guest, name)
                if not text:
                    continue
                count = re.search(r'processed (\d+) insns \(limit (\d+)\)', text)
                stack = re.search(r'stack depth ([0-9+]+)', text)
                verifier.append(dict(run=run.name, mode=mode, program=name, error=error,
                                     processed=count[1] if count else '', limit=count[2] if count else '', stack=stack[1] if stack else ''))
            text = raw(guest, 'workload.trace'); function = raw(guest, 'trace-target').strip()
            buffers = re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)', text); counts = {}
            for line in text.splitlines():
                if (' ' + function + ' <-') not in line:
                    continue
                match = re.match(r'\s*(.+)-[0-9]+\s+\[', line)
                if match:
                    counts[match[1]] = counts.get(match[1], 0) + 1
            trace.extend(dict(run=run.name, mode=mode, function=function, task=task, calls=count,
                              retained=buffers[1] if buffers else '', written=buffers[2] if buffers else '')
                         for task, count in sorted(counts.items()))
            if run == args.run:
                accepted, completed = [], []
                for row in rows(guest, 'arrivals.csv'):
                    if any(row[a] != row[b] for a, b in (('expected_operation', 'operation'), ('expected_first', 'first'), ('expected_second', 'second'))):
                        raise RuntimeError('input differs from external expected operation')
                    if row['event'] == 'accepted':
                        accepted.append(row['operation'])
                    if row['event'] == 'completed_once':
                        completed.append(row['operation'])
                        if row['state'] != '3' or row['holders'] != '0':
                            raise RuntimeError('completed operation retains holder')
                if len(set(accepted)) != len(accepted) or sorted(accepted) != sorted(completed):
                    raise RuntimeError('accepted/completed multiplicity differs')
                for row in rows(guest, 'data-scan.csv'):
                    if row['event'] in ('pending_input_without_frames', 'claimed_completion_without_frames'):
                        if row['pending'] != '1' or row['execution_blockers'] != '0' or row['binding'] != '0' or row['closed'] != '1':
                            raise RuntimeError('pending-only destruction control not established')
                completed_objects = {}
                for row in rows(guest, 'storage.csv'):
                    if row['event'] == 'completed_source_state':
                        completed_objects[row['trial']] = row['complete_mm_storage']
                    if row['event'] in ('all_component_and_bootstrap_descriptors_closed', 'data_removal_with_waiting_input',
                                        'fresh_code_loaded_over_owned_data', 'absent_publication_rollback_preserves_data', 'reactivated_without_state_restore'):
                        if row['storage_live'] != '1' or row['complete_mm_storage'] != completed_objects[row['trial']]:
                            raise RuntimeError('pending input lost its completed source object')
                identities = {row['map_id'] for row in rows(guest, 'storage-meta.csv') if row['map_id'] != '0'}
                if len(identities) != 1:
                    raise RuntimeError('object identity changed across pending input')
    native = {row['trial']: row for row in rows(args.unsafe / 'native', 'cases.csv') if row['event'] == 'reloaded'}
    failures = []
    for row in rows(args.unsafe / 'compiled', 'cases.csv'):
        if row['event'] == 'reloaded':
            expected = native[row['trial']]
            if row['total'] == expected['total']:
                raise RuntimeError('unsafe destruction did not reproduce lost progress')
            failures.append(dict(trial=row['trial'], native_total=expected['total'], compiled_total=row['total'], native_data=expected['data'], compiled_data=row['data']))
    for name in ('cases', 'arrivals', 'storage', 'policy', 'effects', 'data-scan', 'inflight'):
        write(name, rows(args.run / 'compiled', name + '.csv'))
    for suffix, data in (('results', results), ('programs', programs), ('verifier', verifier), ('timings', timings), ('metadata', metadata),
                         ('trace', trace), ('measurements', measurements), ('counterexamples', failures)):
        write(suffix, data)
    context = json.loads(raw(args.run, 'context.json'))
    write('context', [dict(image=context['image'], image_sha256=context['image_sha256'], compiler=json.dumps(context['compiler']), scope=context['scope'])])
    print('Pending-input destruction refuses; complete data and operations match native KVM; both previous modes pass.')


if __name__ == '__main__':
    main()
