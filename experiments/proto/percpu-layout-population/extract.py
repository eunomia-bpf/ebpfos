#!/usr/bin/env python3
"""Check per-CPU population coverage against separate native execution."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_replacement', 'online_only', 'all_possible')
PHASES = ('initialized', 'original_returned', 'offline', 'migrated', 'published', 'online', 'following_returned')
DELTAS = (1, 3, 7, 19)

def text(path):
    return gzip.decompress(path.read_bytes()).decode()

def rows(path):
    return list(csv.DictReader(io.StringIO(text(path))))

def equal(row, expected):
    assert row == {k: str(v) for k, v in expected.items()}, (row, expected)

def write(path, records):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    assert path.stat().st_size <= 1_000_000

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    outputs = {n: [] for n in ('cases', 'stages', 'bindings', 'hotplug', 'summary', 'attempts', 'admission', 'layouts')}
    compared = {}
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert len(verdict) == 1 and all(int(v) == 0 for v in verdict[0].values())
        data = {n: rows(raw / (n + '.csv.gz')) for n in ('cases', 'stages', 'bindings', 'hotplug')}
        assert {n: len(r) for n, r in data.items()} == dict(cases=192, stages=1344, bindings=48, hotplug=208)
        for index, policy in enumerate(POLICIES):
            cohort = [r for r in data['cases'] if r['policy'] == policy]
            assert len(cohort) == 64
            for trial in range(16):
                delta = DELTAS[trial % 4]
                next_delta = delta + 2
                migrations = (0, 3, 4)[index]
                for cpu in range(4):
                    initial, marker = 100 + 13*trial + 31*cpu, 1000 + 17*trial + 43*cpu
                    c1 = initial + delta
                    migrated = index == 2 or index == 1 and cpu < 3
                    wrong = index == 1 and cpu == 3
                    before = marker if wrong else c1
                    after = before + next_delta
                    counter, saved_marker = (c1, after) if wrong else (after, marker)
                    row = [r for r in cohort if int(r['trial']) == trial and int(r['cpu']) == cpu]
                    assert len(row) == 1
                    equal(row[0], dict(mode=mode, policy=policy, trial=trial, cpu=cpu,
                        initial_counter=initial, initial_marker=marker, original_delta=delta, following_delta=next_delta,
                        original_return=c1, following_writer_before=before, following_writer_return=after,
                        following_reader_counter=after, following_reader_return=after + next_delta + 11,
                        writer_generation=int(index != 0), reader_generation=int(index != 0),
                        wire_first=saved_marker if migrated else counter, wire_second=counter if migrated else saved_marker,
                        counter=counter, marker=saved_marker, sum=c1 + after, calls=2, migrated=int(migrated), execution_cpu=cpu, errors=0))
                    selected = [r for r in data['stages'] if (r['policy'], int(r['trial']), int(r['cpu'])) == (policy, trial, cpu)]
                    assert [r['phase'] for r in selected] == list(PHASES)
                    for phase, stage in enumerate(selected):
                        calls = 0 if phase == 0 else 2 if phase == 6 else 1
                        c = initial if calls == 0 else c1 if calls == 1 else counter
                        m = saved_marker if calls == 2 else marker
                        changed = migrated and phase >= 3
                        equal(stage, dict(mode=mode, policy=policy, trial=trial, phase=PHASES[phase], cpu=cpu,
                            layout_changed=int(changed), wire_first=m if changed else c, wire_second=c if changed else m,
                            counter=c, marker=m, sum=0 if calls == 0 else c1 if calls == 1 else c1 + after,
                            calls=calls, migrations=migrations if phase >= 3 else 0))
                hot = [r for r in data['hotplug'] if (r['policy'], int(r['trial'])) == (policy, trial)]
                assert [r['phase'] for r in hot] == ['offline'] + ['migration_returned']*migrations + ['online']
                for event, row in enumerate(hot):
                    destination = event - 1 if 0 < event <= migrations else None
                    # execution_cpu is the last program invocation, not the manager's CPU at this snapshot.
                    last_cpu = 3 if event == 0 or migrations == 0 else 2 if index == 2 else destination if destination is not None else 2
                    equal(row, dict(mode=mode, policy=policy, trial=trial, phase=row['phase'],
                        online='0-3' if row['phase'] == 'online' else '0-2', possible='0-3', execution_cpu=last_cpu,
                        destination_cpu='' if destination is None else destination, migrations=min(event, migrations)))
                link = [r for r in data['bindings'] if (r['policy'], int(r['trial'])) == (policy, trial)]
                assert len(link) == 1 and link[0]['mode'] == mode
                link = link[0]
                if mode == 'compiled' and index:
                    assert all(link[k] == '0' for k in ('writer_attach', 'reader_attach', 'writer_close', 'reader_close'))
                    assert int(link['original_map_id']) > 0 and link['original_map_id'] == link['writer_map_id'] == link['reader_map_id']
                else:
                    assert all(link[k] == '' for k in ('writer_attach', 'reader_attach', 'writer_close', 'reader_close', 'original_map_id', 'writer_map_id', 'reader_map_id'))
            outputs['summary'].append(dict(run=args.run.name, mode=mode, policy=policy, trials=16,
                cpu_records=64, source_calls=128, helper_calls=256, migrations=16*(0,3,4)[index],
                offline_migrations=16 if index == 2 else 0, incorrect_resumed_cpu_records=16 if index == 1 else 0,
                matches_counter_and_return_history=48 if index == 1 else 64, errors=0))
        baseline = {(r['trial'], r['cpu']): r for r in data['cases'] if r['policy'] == 'no_replacement'}
        for row in data['cases']:
            reference = baseline[row['trial'], row['cpu']]
            wrong = row['policy'] == 'online_only' and row['cpu'] == '3'
            for field in ('counter', 'marker', 'sum', 'following_writer_return', 'following_reader_return'):
                assert (row[field] != reference[field]) == wrong, (row, field)
        compared[mode] = {n: [{k:v for k,v in r.items() if k != 'mode'} for r in data[n]] for n in ('cases','stages','hotplug')}
        for name, records in data.items():
            outputs[name].extend(dict(run=args.run.name, **r) for r in records)
        outputs['attempts'].append(dict(run=args.run.name, mode=mode, status='completed_and_extracted', trials=48,
            hotplug_cycles=48, cpu_records=192, source_calls=384, helper_calls=768, migrations=112,
            incorrect_resumed_cpu_records=16, controller_rc=0, errors=0))
    assert compared['native'] == compared['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        admission = rows(path)
        assert len(admission) == 1 and all(int(v) == 0 for v in admission[0].values())
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', text(raw / (program + '-verifier.log.gz')))
        assert match and match[2] == '1000000'
        sizes = rows(raw / (program + '-program.csv.gz'))
        assert len(sizes) == 1 and int(sizes[0]['jit_bytes']) > 0
        outputs['admission'].append(dict(run=args.run.name, program=program, **admission[0], processed=match[1],
            work_limit=match[2], total_states=match[3], peak_states=match[4], **sizes[0]))
    assert len(outputs['admission']) == 65
    layouts = rows(raw / 'layouts.csv.gz')
    assert len(layouts) == 260
    for program in {r['program'] for r in layouts}:
        expected = {'counter':0, 'marker':8, 'sum':16, 'calls':24} if program == 'base' else {'marker':0, 'counter':8, 'sum':16, 'calls':24}
        selected = [r for r in layouts if r['program'] == program]
        assert len(selected) == 4 and {r['member']:int(r['offset']) for r in selected} == expected
        assert all(r['record_bytes'] == '32' and r['member_bytes'] == '8' for r in selected)
    outputs['layouts'] = [dict(run=args.run.name, **r) for r in layouts]
    for name, records in outputs.items():
        write(args.out / (name + '.csv'), records)
    print('384 CPU records / 2688 stages match native/JIT; 16 offline-slot failures per guest; 65 stock loads.')

if __name__ == '__main__':
    main()
