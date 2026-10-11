#!/usr/bin/env python3
"""Independently derive every migration replay state and native/JIT result."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'copy_once', 'saved_claim_replay', 'busy_check_replay')
PHASES = ('initialized', 'original_returned', 'owner_claimed', 'visitor_claimed', 'copy_returned',
          'following_returned', 'before_replay_access', 'replay_returned', 'after_replay_access', 'final_returned')
DELTAS = (1, 3, 7, 19)
REPORT_FIELDS = ('operation', 'execution_cpu', 'returned', 'version_seen', 'claim_previous',
                 'claim_won', 'claims', 'copies', 'copy_skipped', 'publish_previous',
                 'read_value', 'read_return', 'reads', 'deferred', 'write_before', 'write_return', 'writes')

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
    output = {name: [] for name in ('cases', 'stages', 'summary', 'attempts', 'admission', 'maps', 'layouts')}
    compared = {}
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        assert rows(raw / 'verdict.csv.gz') == [dict(failures='0', recursion_misses='0', source_entries='496')]
        cases, stages = rows(raw / 'cases.csv.gz'), rows(raw / 'stages.csv.gz')
        assert len(cases) == 64 and len(stages) == 1280
        for policy, label in enumerate(POLICIES):
            cohort = [r for r in cases if r['policy'] == label]
            assert len(cohort) == 16
            for trial, row in enumerate(cohort):
                initial, marker = 100 + 13*trial, 1000 + 17*trial
                delta = DELTAS[trial % 4]
                following, last, bias = delta + 2, delta + 6, delta + 13
                c1, c2 = initial + delta, initial + delta + following
                c3 = c2 + last
                wrong = policy == 2
                last_before = marker if wrong else c2
                last_return = last_before + last
                equal(row, dict(mode=mode, policy=label, trial=trial, initial_counter=initial,
                    initial_marker=marker, original_delta=delta, following_delta=following, final_delta=last,
                    bias=bias, original_return=c1, owner_claim_previous=0, owner_claim_won=int(policy != 0),
                    visitor_claim_previous=int(policy != 0), visitor_claim_won=0, first_publish_return=int(policy != 0),
                    following_write_before=c1, following_write_return=c2, before_read_value=c2,
                    before_read_return=c2+bias, replay_return=2 if wrong else 0, replay_tag_seen=2 if policy >= 2 else 0,
                    after_read_value=last_before, after_read_return=last_before+bias, final_write_before=last_before,
                    final_write_return=last_return, final_returned=last_return, final_counter=c2 if wrong else c3,
                    final_marker=last_return if wrong else marker, final_sum=c1+c2+last_return, final_calls=3,
                    final_tag=2 if policy else 0, owner_claims=int(policy != 0), visitor_claims=int(policy != 0),
                    copies=2 if wrong else int(policy != 0), copy_skipped=int(policy == 3),
                    publish_previous=2 if wrong else int(policy != 0), reader_calls=2, writer_calls=3,
                    source_entries=9 if policy >= 2 else 8 if policy else 5, errors=0))
                selected = [r for r in stages if (r['policy'], int(r['trial'])) == (label, trial)]
                assert [(r['phase'], int(r['actor'])) for r in selected] == [(p, a) for p in PHASES for a in (0, 1)]
                for phase, name in enumerate(PHASES):
                    transferred = bool(policy and phase >= 4 and not (wrong and phase >= 7))
                    counter = initial if phase == 0 else c1 if phase < 5 else c2 if phase < 9 or wrong else c3
                    current_marker = last_return if wrong and phase == 9 else marker
                    tag = 0 if not policy or phase < 2 else 1 if phase < 4 else 2
                    for actor in (0, 1):
                        report = dict.fromkeys(REPORT_FIELDS, 0)
                        if actor == 0 and phase >= 1:
                            report.update(operation=1, execution_cpu=2, returned=c1,
                                          write_before=initial, write_return=c1, writes=1)
                            if policy and phase >= 2:
                                report.update(operation=2, returned=0, claim_previous=0, claim_won=1, claims=1)
                            if policy and phase >= 4:
                                report.update(operation=4, returned=1, version_seen=1, copies=1, publish_previous=1)
                            if phase >= 5:
                                report.update(operation=1, returned=c2, version_seen=tag,
                                              write_before=c1, write_return=c2, writes=2)
                            if policy >= 2 and phase >= 7:
                                report.update(operation=4, returned=2 if wrong else 0, version_seen=2,
                                              copies=2 if wrong else 1, copy_skipped=int(policy == 3),
                                              publish_previous=2 if wrong else 1)
                            if phase == 9:
                                report.update(operation=1, returned=last_return, version_seen=tag,
                                              write_before=last_before, write_return=last_return, writes=3)
                        if actor == 1:
                            if policy and phase >= 3:
                                report.update(operation=2, execution_cpu=1, returned=1, version_seen=1,
                                              claim_previous=1, claim_won=0, claims=1)
                            if phase >= 6:
                                report.update(operation=3, execution_cpu=1, returned=c2+bias, version_seen=tag,
                                              read_value=c2, read_return=c2+bias, reads=1)
                            if phase >= 8:
                                report.update(returned=last_before+bias, read_value=last_before,
                                              read_return=last_before+bias, reads=2)
                        equal(selected[2*phase + actor], dict(mode=mode, policy=label, trial=trial, phase=name,
                            actor=actor, transferred=int(transferred), word0=current_marker if transferred else counter,
                            word1=counter if transferred else current_marker, counter=counter, marker=current_marker,
                            sum=0 if phase == 0 else c1 if phase < 5 else c1+c2 if phase < 9 else c1+c2+last_return,
                            calls=0 if phase == 0 else 1 if phase < 5 else 2 if phase < 9 else 3, version=tag, **report))
            output['summary'].append(dict(run=args.run.name, mode=mode, policy=label, trials=16,
                source_entries=144 if policy >= 2 else 128 if policy else 80, writes=48, reads=32,
                claims=32 if policy else 0, claim_winners=16 if policy else 0, claim_losers=16 if policy else 0,
                copies=32 if policy == 2 else 16 if policy else 0, replay_attempts=16 if policy >= 2 else 0,
                applied_replays=16 if policy == 2 else 0, skipped_replays=16 if policy == 3 else 0,
                wrong_after_replay_reads=16 if policy == 2 else 0,
                wrong_final_writes=16 if policy == 2 else 0, final_states_matching_baseline=0 if policy == 2 else 16, errors=0))
        baseline = {r['trial']: r for r in cases if r['policy'] == 'no_migration'}
        for row in cases:
            reference = baseline[row['trial']]
            for field in ('original_return', 'following_write_before', 'following_write_return',
                          'before_read_value', 'before_read_return', 'final_calls'):
                assert row[field] == reference[field], (row, field)
            for field in ('after_read_value', 'after_read_return', 'final_write_before', 'final_write_return',
                          'final_returned', 'final_counter', 'final_marker', 'final_sum'):
                assert (row[field] != reference[field]) == (row['policy'] == 'saved_claim_replay'), (row, field)
        compared[mode] = [[{k:v for k,v in row.items() if k != 'mode'} for row in data] for data in (cases, stages)]
        output['cases'].extend(dict(run=args.run.name, **r) for r in cases)
        output['stages'].extend(dict(run=args.run.name, **r) for r in stages)
        output['attempts'].append(dict(run=args.run.name, mode=mode, status='completed_and_extracted',
            trials=64, source_entries=496, writes=192, reads=128, claims=96, claim_winners=48,
            claim_losers=48, copies=64, applied_replays=16, skipped_replays=16,
            wrong_after_replay_reads=16, wrong_final_writes=16, controller_rc=0, errors=0))
    assert compared['native'] == compared['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        assert rows(path) == [dict(error='0')]
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', text(raw / (program+'-verifier.log.gz')))
        assert match and match[2] == '1000000'
        sizes = rows(raw / (program+'-program.csv.gz'))
        assert len(sizes) == 1 and int(sizes[0]['jit_bytes']) > 0
        assert len(gzip.decompress((raw / (program+'-jit.bin.gz')).read_bytes())) == int(sizes[0]['jit_bytes'])
        assert len(gzip.decompress((raw / (program+'-translated.bin.gz')).read_bytes())) == 8*int(sizes[0]['instructions'])
        output['admission'].append(dict(run=args.run.name, program=program, error=0, processed=match[1],
            work_limit=match[2], total_states=match[3], peak_states=match[4], **sizes[0]))
    assert len(output['admission']) == 64
    maps, layouts = rows(raw / 'maps.csv.gz'), rows(raw / 'layouts.csv.gz')
    assert len(maps) == 128 and len(layouts) == 320
    for program in {r['program'] for r in maps}:
        selected = [r for r in maps if r['program'] == program]
        assert {r['map']: tuple(int(r[k]) for k in ('type', 'key_bytes', 'value_bytes', 'max_entries')) for r in selected} == dict(state=(2,4,40,1), report=(2,4,136,2))
        assert len(selected) == 2 and len({r['id'] for r in selected}) == 2 and all(int(r['id']) > 0 for r in selected)
        members = [r for r in layouts if r['program'] == program]
        assert len(members) == 5 and {r['member']: int(r['offset']) for r in members} == dict(word0=0,word1=8,sum=16,calls=24,version=32)
        assert all(r['record_bytes'] == '40' and r['member_bytes'] == '8' for r in members)
    output['maps'] = [dict(run=args.run.name, **r) for r in maps]
    output['layouts'] = [dict(run=args.run.name, **r) for r in layouts]
    for name, records in output.items():
        write(args.out / (name+'.csv'), records)
    print('128 trials / 2560 states match native/JIT; 16 applied replays corrupt state per guest; 16 checked replays skip; 64 stock admissions.')

if __name__ == '__main__':
    main()
