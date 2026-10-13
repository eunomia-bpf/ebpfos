#!/usr/bin/env python3
"""Extract accepted scalar operations across independently loaded layouts in KVM."""
import argparse
import csv
import gzip
import io
import json
import re
import statistics
from pathlib import Path
from run_minmax import HERE


def raw(root, name):
    path = root / (name + '.gz')
    return gzip.decompress(path.read_bytes()).decode() if path.exists() else ''


def rows(root, name):
    return list(csv.DictReader(io.StringIO(raw(root, name))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--regression', type=Path, required=True)
    parser.add_argument('--to', type=Path, default=HERE)
    args = parser.parse_args()

    def write(suffix, data):
        fields = list(dict.fromkeys(key for row in data for key in row))
        path = args.to / ('loaded-arrivals-' + suffix + '.csv')
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        if path.stat().st_size > 1000000:
            raise RuntimeError('extract too large: ' + str(path))

    results, programs, verifier, timings, ordinary, trace, measurements = [], [], [], [], [], [], []
    streams = ('cases.csv', 'policy.csv', 'inflight.csv', 'effects.csv',
               'effect-verdict.csv', 'migrations.csv', 'migration-verdict.csv')
    for run in (args.run, args.regression):
        arrival_mode = run == args.run
        compared = streams + (('arrivals.csv', 'arrival-verdict.csv') if arrival_mode else ())
        for name in compared:
            if not raw(run / 'native', name) or raw(run / 'native', name) != raw(run / 'compiled', name):
                raise RuntimeError('missing or different stream: ' + str(run / name))
        for mode in ('native', 'compiled'):
            guest = run / mode
            result = dict(run=run.name, mode=mode, arrivals=int(arrival_mode),
                          control_rc=raw(guest, 'control.rc').strip(),
                          workload_rc=raw(guest, 'workload.rc').strip())
            for name, prefix in (('verdict.csv', ''), ('effect-verdict.csv', 'effect_'),
                                 ('migration-verdict.csv', 'migration_'),
                                 *([('arrival-verdict.csv', 'arrival_')] if arrival_mode else [])):
                record = rows(guest, name)[0]
                if record['failures'] != '0':
                    raise RuntimeError('failed verdict: ' + str(guest / name))
                result.update({prefix + key: value for key, value in record.items()})
            if result['control_rc'] != '0' or result['workload_rc'] != '0':
                raise RuntimeError('failed guest: ' + str(guest))
            result.update({('rows_' + name.removesuffix('.csv')): len(rows(guest, name))
                           for name in compared if not name.endswith('verdict.csv')})
            results.append(result)
            for name, target in (('programs.csv', programs), ('timings.csv', timings), ('ordinary.csv', ordinary)):
                target.extend(dict(run=run.name, mode=mode, **row) for row in rows(guest, name))
            admission = rows(guest, 'manager-admission.csv')
            for name, error in [('manager-verifier.log', admission[0]['error'] if admission else '')] + [
                    (f'child-{number}-verifier.log', '0') for number in range(9)]:
                text = raw(guest, name)
                if not text:
                    continue
                count = re.search(r'processed (\d+) insns \(limit (\d+)\)', text)
                stack = re.search(r'stack depth ([0-9+]+)', text)
                verifier.append(dict(run=run.name, mode=mode, program=name, error=error,
                                     processed=count[1] if count else '', limit=count[2] if count else '',
                                     stack=stack[1] if stack else ''))
            for name in ('timings.csv', 'ordinary.csv'):
                samples = rows(guest, name)
                for field in samples[0]:
                    if not field.endswith('_ns'):
                        continue
                    values = [int(row[field]) for row in samples]
                    measurements.append(dict(run=run.name, mode=mode, phase=field, samples=len(values),
                                             median_ns=statistics.median(values), min_ns=min(values), max_ns=max(values)))
            text = raw(guest, 'workload.trace')
            function = raw(guest, 'trace-target').strip()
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
            if arrival_mode:
                accepted, completed = [], []
                for row in rows(guest, 'arrivals.csv'):
                    if any(row[expected] != row[observed] for expected, observed in (
                            ('expected_operation', 'operation'), ('expected_first', 'first'), ('expected_second', 'second'))):
                        raise RuntimeError('retained input differs from external expected operation')
                    if len(row['complete_record']) != 96:
                        raise RuntimeError('incomplete operation record')
                    if row['event'] == 'accepted':
                        accepted.append(row['operation'])
                        if row['state'] != '1':
                            raise RuntimeError('accepted input is not waiting')
                    if row['event'] == 'claimed_in_published_version':
                        # holders is the runtime bit mask; pending entry is 4.
                        if row['state'] != '2' or row['holders'] != '4' or row['slot_version'] != row['binding']:
                            raise RuntimeError('operation and execution segment do not share publication')
                    if row['event'] == 'completed_once':
                        completed.append(row['operation'])
                        if row['state'] != '3' or row['holders'] != '0':
                            raise RuntimeError('completed operation retains an execution holder')
                if len(set(accepted)) != len(accepted) or sorted(accepted) != sorted(completed):
                    raise RuntimeError('accepted/completed operation multiplicity differs')
                if len(accepted) != int(result['arrival_accepted']):
                    raise RuntimeError('verdict and operation stream differ')
    for name in ('cases', 'policy', 'inflight', 'effects', 'migrations', 'arrivals'):
        write(name, rows(args.run / 'compiled', name + '.csv'))
    for suffix, data in (('results', results), ('programs', programs), ('verifier', verifier),
                         ('timings', timings), ('ordinary', ordinary), ('trace', trace), ('measurements', measurements)):
        write(suffix, data)
    context = json.loads(raw(args.run, 'context.json'))
    write('context', [dict(image=context['image'], image_sha256=context['image_sha256'],
                           compiler=json.dumps(context['compiler']), scope=context['scope'])])
    write('schema', [json.loads(raw(args.run, 'migration.json'))])
    print('Accepted operations, loaded layouts, complete rollback storage and default regression match separate KVM.')


if __name__ == '__main__':
    main()
