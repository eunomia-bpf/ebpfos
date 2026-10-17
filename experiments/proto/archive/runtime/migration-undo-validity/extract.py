#!/usr/bin/env python3
"""Derive the expected returned-error states independently of the C bodies."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'blind_before_save', 'valid_before_save', 'blind_after_save',
            'valid_after_save', 'blind_after_store', 'valid_after_store')
PHASES = ('initialized', 'original_returned', 'owner_claimed', 'prefix_failed', 'busy_access',
          'abort_returned', 'after_abort_access', 'following_returned', 'final_access')
REPORT = ('operation', 'execution_cpu', 'returned', 'version_seen', 'claims', 'claim_previous',
          'claim_won', 'prefix_calls', 'prefix_failures', 'failpoint', 'phase_previous', 'abort_calls',
          'undo_applied', 'undo_skipped', 'undo_valid_seen', 'undo_value', 'reads', 'deferred',
          'read_value', 'read_return', 'writes', 'write_before', 'write_return')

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
    output = {k: [] for k in ('cases', 'stages', 'summary', 'attempts', 'admission', 'maps', 'layouts')}
    compared = {}
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        assert rows(raw / 'verdict.csv.gz') == [dict(failures='0', recursion_misses='0', source_entries='848')]
        cases, stages = rows(raw / 'cases.csv.gz'), rows(raw / 'stages.csv.gz')
        assert len(cases) == 112 and len(stages) == 2016
        for policy, label in enumerate(POLICIES):
            point = (policy + 1) // 2 if policy else 0
            checked = bool(policy and policy % 2 == 0)
            wrong = policy == 1
            applied = int(bool(policy) and not (checked and point == 1))
            skipped = int(checked and point == 1)
            cohort = [r for r in cases if r['policy'] == label]
            assert len(cohort) == 16
            for trial, row in enumerate(cohort):
                initial, marker = 100 + 13*trial, 1000 + 17*trial
                delta = (1, 3, 7, 19)[trial % 4]
                following, bias = delta + 2, delta + 13
                c1 = initial + delta
                restored = 0 if wrong else c1
                final = restored + following
                saved = c1 if point >= 2 else 0
                equal(row, dict(mode=mode, policy=label, trial=trial, initial_counter=initial,
                    initial_marker=marker, original_delta=delta, following_delta=following, bias=bias,
                    failpoint=point, checked_undo=int(checked), original_return=c1, prefix_return=5 if policy else 0,
                    failed_word0=marker if point == 3 else c1, failed_saved_counter=saved,
                    failed_saved_valid=int(point >= 2), failed_phase=3 if policy else 0,
                    busy_read_return=0 if policy else c1+bias, abort_return=int(bool(policy)),
                    undo_valid_seen=int(point >= 2), undo_value=saved, undo_applied=applied, undo_skipped=skipped,
                    after_read_value=restored, after_read_return=restored+bias, following_write_before=restored,
                    following_write_return=final, final_read_value=final, final_read_return=final+bias,
                    final_counter=final, final_marker=marker, final_sum=c1+final, final_calls=2, final_tag=0,
                    saved_counter=saved, saved_valid=0, progress_phase=0, claims=int(bool(policy)),
                    prefix_calls=int(bool(policy)), prefix_failures=int(bool(policy)), abort_calls=int(bool(policy)),
                    reader_calls=3, deferred=int(bool(policy)), writer_calls=2, source_entries=8 if policy else 5, errors=0))
                selected = [r for r in stages if (r['policy'], int(r['trial'])) == (label, trial)]
                assert [(r['phase'], int(r['actor'])) for r in selected] == [(p,a) for p in PHASES for a in (0,1)]
                for phase, name in enumerate(PHASES):
                    counter = initial if phase == 0 else c1
                    if phase >= 3 and point == 3:
                        counter = marker
                    if phase >= 5:
                        counter = restored
                    if phase >= 7:
                        counter = final
                    busy = bool(policy and 2 <= phase <= 4)
                    for actor in (0,1):
                        report = dict.fromkeys(REPORT, 0)
                        if actor == 0 and phase >= 1:
                            report.update(operation=1, execution_cpu=2, returned=c1, writes=1,
                                          write_before=initial, write_return=c1)
                            if policy and phase >= 2:
                                report.update(operation=2, returned=0, claims=1, claim_won=1)
                            if policy and phase >= 3:
                                report.update(operation=4, version_seen=1, returned=5, prefix_calls=1,
                                              prefix_failures=1, failpoint=point)
                            if policy and phase >= 5:
                                report.update(operation=5, version_seen=1, returned=1, abort_calls=1,
                                              undo_applied=applied, undo_skipped=skipped,
                                              undo_valid_seen=int(point >= 2), undo_value=saved)
                            if phase >= 7:
                                report.update(operation=1, version_seen=0, returned=final, writes=2,
                                              write_before=restored, write_return=final)
                        if actor == 1 and phase >= 4:
                            report.update(operation=3, execution_cpu=1, version_seen=int(bool(policy)),
                                          returned=0 if policy else c1+bias, reads=1, deferred=int(bool(policy)),
                                          read_value=0 if policy else c1, read_return=0 if policy else c1+bias)
                            if phase >= 6:
                                report.update(version_seen=0, returned=restored+bias, reads=2,
                                              read_value=restored, read_return=restored+bias)
                            if phase >= 8:
                                report.update(returned=final+bias, reads=3, read_value=final, read_return=final+bias)
                        equal(selected[2*phase+actor], dict(mode=mode, policy=label, trial=trial, phase=name,
                            actor=actor, word0=counter, word1=marker,
                            sum=0 if phase == 0 else c1 if phase < 7 else c1+final,
                            calls=0 if phase == 0 else 1 if phase < 7 else 2, version=int(busy),
                            saved_counter=saved if phase >= 3 else 0,
                            saved_valid=int(point >= 2 and 3 <= phase <= 4),
                            progress_phase=3 if policy and 3 <= phase <= 4 else 0, **report))
            output['summary'].append(dict(run=args.run.name, mode=mode, policy=label, trials=16,
                source_entries=128 if policy else 80, writes=32, reads=48, claims=16 if policy else 0,
                prefix_failures=16 if policy else 0, busy_reads_deferred=16 if policy else 0,
                aborts=16 if policy else 0, undos_applied=16*applied, undos_skipped=16*skipped,
                wrong_after_abort_reads=16 if wrong else 0, wrong_following_writes=16 if wrong else 0,
                final_states_matching_baseline=0 if wrong else 16, errors=0))
        baseline = {r['trial']:r for r in cases if r['policy'] == 'no_migration'}
        for row in cases:
            ref = baseline[row['trial']]
            for field in ('original_return', 'final_marker', 'final_calls', 'final_tag'):
                assert row[field] == ref[field], (row, field)
            for field in ('after_read_value', 'after_read_return', 'following_write_before', 'following_write_return',
                          'final_read_value', 'final_read_return', 'final_counter', 'final_sum'):
                assert (row[field] != ref[field]) == (row['policy'] == 'blind_before_save'), (row, field)
        compared[mode] = [[{k:v for k,v in r.items() if k != 'mode'} for r in data] for data in (cases, stages)]
        output['cases'].extend(dict(run=args.run.name, **r) for r in cases)
        # The raw reports retain both actors. The committed state extract keeps
        # each shared snapshot once, after validating every actor field above.
        output['stages'].extend(dict(run=args.run.name, **{k:v for k,v in r.items()
            if k in ('mode','policy','trial','phase','word0','word1','sum','calls','version',
                     'saved_counter','saved_valid','progress_phase')})
            for r in stages if r['actor'] == '0')
        output['attempts'].append(dict(run=args.run.name, mode=mode, status='completed_and_extracted',
            trials=112, source_entries=848, writes=224, reads=336, claims=96, prefix_failures=96,
            aborts=96, undos_applied=80, undos_skipped=16, wrong_after_abort_reads=16,
            wrong_following_writes=16, controller_rc=0, errors=0))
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
        lengths = rows(raw / (program+'-lengths.csv.gz'))
        assert sum(int(r['bytes']) for r in lengths) == int(sizes[0]['jit_bytes'])
        output['admission'].append(dict(run=args.run.name, program=program, error=0, processed=match[1],
            work_limit=match[2], total_states=match[3], peak_states=match[4], **sizes[0]))
    assert len(output['admission']) == 112
    maps, layouts = rows(raw / 'maps.csv.gz'), rows(raw / 'layouts.csv.gz')
    assert len(maps) == 336 and len(layouts) == 112*31
    expected_records = dict(shared_state=('word0','word1','sum','calls','version'),
                            journal_state=('saved_counter','saved_valid','phase'), observations=REPORT)
    for program in {r['program'] for r in maps}:
        selected = [r for r in maps if r['program'] == program]
        assert {r['map']:tuple(int(r[k]) for k in ('type','key_bytes','value_bytes','max_entries')) for r in selected} == dict(state=(2,4,40,1), journal=(2,4,24,1), report=(2,4,184,2))
        assert len(selected) == 3 and len({r['id'] for r in selected}) == 3 and all(int(r['id']) > 0 for r in selected)
        for record, fields in expected_records.items():
            members = [r for r in layouts if r['program'] == program and r['record'] == record]
            assert len(members) == len(fields)
            assert {r['member']:int(r['offset']) for r in members} == {f:8*i for i,f in enumerate(fields)}
            assert all(int(r['record_bytes']) == 8*len(fields) and r['member_bytes'] == '8' for r in members)
    output['maps'] = [dict(run=args.run.name, **r) for r in maps]
    unique_layouts = {tuple((k,v) for k,v in r.items() if k != 'program') for r in layouts}
    assert len(unique_layouts) == 31
    output['layouts'] = [dict(run=args.run.name, programs=112, **dict(r)) for r in sorted(unique_layouts)]
    for name, records in output.items():
        write(args.out / (name+'.csv'), records)
    print('224 trials / 2016 shared states / 4032 actor reports match native/JIT; 16 blind pre-save undos corrupt state per guest; all 48 validity controls preserve it; 112 stock admissions.')

if __name__ == '__main__':
    main()
