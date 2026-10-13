#!/usr/bin/env python3
"""Extract storage lifetime, the unowned counterexample and reactivation in KVM."""
import argparse
import csv
import gzip
import json
import re
import statistics
from pathlib import Path
from extract_loaded_arrivals import raw, rows
from run_minmax import HERE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--unpinned', type=Path, required=True)
    parser.add_argument('--host-failure', type=Path, required=True)
    parser.add_argument('--regression', type=Path, required=True)
    parser.add_argument('--to', type=Path, default=HERE)
    args = parser.parse_args()

    def write(suffix, data):
        fields = list(dict.fromkeys(key for row in data for key in row))
        path = args.to / ('owned-storage-' + suffix + '.csv')
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        if path.stat().st_size > 1000000:
            raise RuntimeError('extract too large: ' + str(path))

    results = [dict(run=args.host_failure.name, mode='host',
                    diagnostic='unused no-reference diagnostic helper; no guest')]
    programs, metadata, verifier, timings, ordinary, trace, measurements = [], [], [], [], [], [], []
    streams = ('cases.csv', 'policy.csv', 'inflight.csv', 'effects.csv', 'effect-verdict.csv', 'held-state.csv')
    for run in (args.unpinned, args.run, args.regression):
        storage = run != args.regression
        successful = run != args.unpinned
        compared = streams + (('storage.csv', 'storage-verdict.csv') if storage else ())
        if successful:
            for name in compared:
                if not raw(run / 'native', name) or raw(run / 'native', name) != raw(run / 'compiled', name):
                    raise RuntimeError('missing or different stream: ' + str(run / name))
        for mode in ('native', 'compiled'):
            guest = run / mode
            result = dict(run=run.name, mode=mode, storage=int(storage),
                          diagnostic='missing data owner' if not successful else 'owned reference' if storage else 'previous mode',
                          control_rc=raw(guest, 'control.rc').strip(), workload_rc=raw(guest, 'workload.rc').strip())
            for name, prefix in (('verdict.csv', ''), ('effect-verdict.csv', 'effect_'),
                                 *([('storage-verdict.csv', 'storage_')] if storage else [])):
                record = rows(guest, name)[0]
                if successful and record['failures'] != '0':
                    raise RuntimeError('failed verdict: ' + str(guest / name))
                result.update({(key if prefix == 'storage_' and 'storage' in key else prefix + key): value
                               for key, value in record.items()})
            if successful and (result['control_rc'] != '0' or result['workload_rc'] != '0'):
                raise RuntimeError('failed guest: ' + str(guest))
            result.update({('rows_' + name.removesuffix('.csv')): len(rows(guest, name))
                           for name in compared if not name.endswith('verdict.csv')})
            results.append(result)
            for name, target in (('programs.csv', programs), ('timings.csv', timings),
                                 ('ordinary.csv', ordinary), *([('storage-meta.csv', metadata), ('storage-timings.csv', timings)] if storage else [])):
                target.extend(dict(run=run.name, mode=mode, **row) for row in rows(guest, name))
            admission = rows(guest, 'manager-admission.csv')
            for name, error in [('manager-verifier.log', admission[0]['error'] if admission else '')] + [
                    (f'child-{number}-verifier.log', '0') for number in range(int(result['loads']))]:
                text = raw(guest, name)
                if not text:
                    continue
                count = re.search(r'processed (\d+) insns \(limit (\d+)\)', text)
                stack = re.search(r'stack depth ([0-9+]+)', text)
                verifier.append(dict(run=run.name, mode=mode, program=name, error=error,
                                     processed=count[1] if count else '', limit=count[2] if count else '',
                                     stack=stack[1] if stack else ''))
            for name in ('timings.csv', 'ordinary.csv', *(['storage-timings.csv'] if storage else [])):
                samples = rows(guest, name)
                for field in samples[0]:
                    if not field.endswith('_ns'):
                        continue
                    values = [int(row[field]) for row in samples]
                    measurements.append(dict(run=run.name, mode=mode, phase=field, samples=len(values),
                                             median_ns=statistics.median(values), min_ns=min(values), max_ns=max(values)))
            text = raw(guest, 'workload.trace'); function = raw(guest, 'trace-target').strip()
            buffers = re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)', text)
            counts = {}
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
                completed_storage = {}
                for row in rows(guest, 'storage.csv'):
                    ended = row['event'] == 'data_lifetime_ended'
                    if len(row['complete_mm_storage']) != (0 if ended else 2432):
                        raise RuntimeError('incomplete retained mm_struct observation')
                    if not ended and row['storage_live'] != '1':
                        raise RuntimeError('owned storage descriptor is absent')
                    if row['event'] == 'completed_source_state':
                        completed_storage[row['trial']] = row['complete_mm_storage']
                    if row['event'] in ('all_component_and_bootstrap_descriptors_closed',
                                        'fresh_code_loaded_over_owned_data',
                                        'absent_publication_rollback_preserves_data',
                                        'reactivated_without_state_restore',
                                        'stale_storage_release_preserved_new_owner'):
                        if row['complete_mm_storage'] != completed_storage[row['trial']]:
                            raise RuntimeError('completed object changed across code absence or rollback')
                identities = {row['map_id'] for row in rows(guest, 'storage-meta.csv') if row['map_id'] != '0'}
                if len(identities) != 1:
                    raise RuntimeError('compatible reactivation changed object identity')
    counterexamples = []
    native = {row['trial']: row for row in rows(args.unpinned / 'native', 'cases.csv') if row['event'] == 'reloaded'}
    for row in rows(args.unpinned / 'compiled', 'cases.csv'):
        if row['event'] != 'reloaded':
            continue
        expected = native[row['trial']]
        counterexamples.append(dict(trial=row['trial'], native_total=expected['total'], compiled_total=row['total'],
                                    native_data=expected['data'], compiled_data=row['data'],
                                    native_exec=expected['exec'], compiled_exec=row['exec'],
                                    native_stack=expected['stack'], compiled_stack=row['stack']))
        if row['total'] == expected['total'] or row['data'] == expected['data']:
            raise RuntimeError('the no-reference control did not reproduce lost completed accounting')
    for name in ('cases', 'policy', 'inflight', 'effects', 'held-state', 'storage'):
        write(name, rows(args.run / 'compiled', name + '.csv'))
    for suffix, data in (('results', results), ('programs', programs), ('metadata', metadata), ('verifier', verifier),
                         ('timings', timings), ('ordinary', ordinary), ('trace', trace), ('measurements', measurements),
                         ('counterexamples', counterexamples)):
        write(suffix, data)
    context = json.loads(raw(args.run, 'context.json'))
    write('context', [dict(image=context['image'], image_sha256=context['image_sha256'],
                           compiler=json.dumps(context['compiler']), scope=context['scope'])])
    print('Unowned-state loss reproduced; owned state, code reactivation and previous mode match separate KVM.')


if __name__ == '__main__':
    main()
