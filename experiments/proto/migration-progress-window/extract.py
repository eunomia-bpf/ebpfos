#!/usr/bin/env python3
"""Calculate the held-prefix schedule independently and extract every attempt."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'phase_after_store', 'reserve_before_store', 'join_before_reentry')
PHASES = ('initialized', 'original_returned', 'owner_claimed', 'prefix_held', 'reentry_window',
          'prefix_returned', 'reentry_finished', 'suffix_returned', 'after_copy_access',
          'following_returned', 'final_access')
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

def functional(run, mode, output):
    raw = run / mode
    assert text(raw / 'control.rc.gz').strip() == '0'
    assert rows(raw / 'verdict.csv.gz') == [dict(failures='0', recursion_misses='0', source_entries='496')]
    cases, stages = rows(raw / 'cases.csv.gz'), rows(raw / 'stages.csv.gz')
    assert len(cases) == 64 and len(stages) == 704
    for policy, label in enumerate(POLICIES):
        cohort = [r for r in cases if r['policy'] == label]
        assert len(cohort) == 16
        for trial, row in enumerate(cohort):
            initial, marker = 100 + 13*trial, 1000 + 17*trial
            delta = DELTAS[trial % 4]
            following, bias = delta + 2, delta + 13
            c1 = initial + delta
            wrong = policy == 1
            start = marker if wrong else c1
            final = start + following
            equal(row, dict(mode=mode, policy=label, trial=trial, initial_counter=initial,
                initial_marker=marker, original_delta=delta, following_delta=following, bias=bias,
                original_return=c1, claim_previous=0, claim_won=int(policy != 0), held_word0=marker if policy else c1,
                held_saved_counter=c1 if policy else 0, held_phase=3 if policy == 2 else 0,
                held_caller_done=int(policy == 0), window_saved_counter=start if policy else 0,
                window_phase=1 if wrong else 3 if policy == 2 else 0, window_caller_done=int(policy == 0),
                owner_prefix_return=start if policy else 0, reentry_phase_seen=3 if policy == 2 else 1 if policy == 3 else 0,
                reentry_return=marker if wrong else 0, reentry_applied=int(wrong), reentry_skipped=int(policy >= 2),
                reentry_cpu=int(policy != 0), suffix_return=int(policy != 0), after_read_value=start,
                after_read_return=start+bias, following_write_before=start, following_write_return=final,
                final_read_value=final, final_read_return=final+bias, final_counter=final, final_marker=marker,
                final_sum=c1+final, final_calls=2, final_tag=2 if policy else 0, saved_counter=start if policy else 0,
                progress_phase=2 if policy else 0, claimed=int(policy != 0), claims=int(policy != 0),
                prefix_calls=2 if policy else 0, prefix_applied=2 if wrong else int(policy != 0),
                prefix_skipped=int(policy >= 2), suffix_applied=int(policy != 0), reader_calls=2, writer_calls=2,
                reached=int(policy != 0), release=int(policy != 0), done=int(policy != 0), timeouts=0,
                source_entries=9 if policy else 4, errors=0))
            selected = [r for r in stages if (r['policy'], int(r['trial'])) == (label, trial)]
            assert [r['phase'] for r in selected] == list(PHASES)
            for phase, stage in enumerate(selected):
                journal_saved = 0 if not policy or phase < 3 else marker if wrong and phase >= 4 else c1
                journal_phase = 0
                if policy:
                    if phase >= 7:
                        journal_phase = 2
                    elif phase >= 5 or (wrong and phase == 4):
                        journal_phase = 1
                    elif phase >= 3 and policy == 2:
                        journal_phase = 3
                equal(stage, dict(mode=mode, policy=label, trial=trial, phase=PHASES[phase],
                    word0=marker if policy and phase >= 3 else initial if phase == 0 else final if phase >= 9 else c1,
                    word1=marker if not policy or phase < 7 else final if phase >= 9 else start,
                    sum=0 if phase == 0 else c1 if phase < 9 else c1+final,
                    calls=0 if phase == 0 else 1 if phase < 9 else 2,
                    version=0 if not policy or phase < 2 else 1 if phase < 7 else 2,
                    saved_counter=journal_saved, progress_phase=journal_phase,
                    claimed=int(bool(policy) and phase >= 2), reached=int(bool(policy) and phase >= 3),
                    release=int(bool(policy) and phase >= 5), done=int(bool(policy) and phase >= 5), timeouts=0,
                    caller_done=int(not policy or phase < 3 or phase >= 5)))
        output['summary'].append(dict(run=run.name, mode=mode, policy=label, trials=16,
            source_entries=144 if policy else 64, writes=32, reads=32, claims=16 if policy else 0,
            prefix_calls=32 if policy else 0, prefix_applied=32 if policy == 1 else 16 if policy else 0,
            prefix_skipped=16 if policy >= 2 else 0, suffix_applied=16 if policy else 0,
            held_prefixes=16 if policy else 0, reentries_before_owner_return=16 if policy in (1,2) else 0,
            saved_counter_overwritten=16 if policy == 1 else 0, wrong_counter_histories=16 if policy == 1 else 0,
            final_states_matching_baseline=0 if policy == 1 else 16, timeouts=0, errors=0))
    baseline = {r['trial']: r for r in cases if r['policy'] == 'no_migration'}
    for row in cases:
        reference = baseline[row['trial']]
        for field in ('original_return', 'final_marker', 'final_calls'):
            assert row[field] == reference[field], (row, field)
        for field in ('after_read_value', 'after_read_return', 'following_write_before', 'following_write_return',
                      'final_read_value', 'final_read_return', 'final_counter', 'final_sum'):
            assert (row[field] != reference[field]) == (row['policy'] == 'phase_after_store'), (row, field)
    output['cases'].extend(dict(run=run.name, **r) for r in cases)
    output['stages'].extend(dict(run=run.name, **r) for r in stages)
    output['attempts'].append(dict(run=run.name, mode=mode, status='completed_and_extracted', trials=64,
        source_entries=496, writes=128, reads=128, claims=48, prefix_calls=96, prefix_applied=64,
        prefix_skipped=32, suffix_applied=48, held_prefixes=48, wrong_counter_histories=16,
        controller_rc=0, admission_error=0, timeouts=0, errors=0))
    return [[{k:v for k,v in row.items() if k != 'mode'} for row in data] for data in (cases, stages)]

def admissions(run, output, rejected=False):
    raw = run / 'compiled'
    paths = sorted(raw.glob('*-admission.csv.gz'))
    assert len(paths) == (1 if rejected else 64)
    for path in paths:
        program = path.name.removesuffix('-admission.csv.gz')
        error = -13 if rejected else 0
        assert rows(path) == [dict(error=str(error))]
        log = text(raw / (program+'-verifier.log.gz'))
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', log)
        assert match and match[2] == '1000000'
        sizes = dict(instructions='', jit_bytes='', functions='')
        if rejected:
            assert 'R3 type=map_value expected=fp' in log
            assert not (raw / (program+'-program.csv.gz')).exists()
        else:
            sizes_list = rows(raw / (program+'-program.csv.gz'))
            assert len(sizes_list) == 1
            sizes = sizes_list[0]
            assert int(sizes['jit_bytes']) > 0
            assert len(gzip.decompress((raw / (program+'-jit.bin.gz')).read_bytes())) == int(sizes['jit_bytes'])
            assert len(gzip.decompress((raw / (program+'-translated.bin.gz')).read_bytes())) == 8*int(sizes['instructions'])
        output['admission'].append(dict(run=run.name, program=program, error=error, processed=match[1],
            work_limit=match[2], total_states=match[3], peak_states=match[4], **sizes))
    maps, layouts = rows(raw / 'maps.csv.gz'), rows(raw / 'layouts.csv.gz')
    assert len(maps) == (0 if rejected else 256) and len(layouts) == (5 if rejected else 320)
    for program in {r['program'] for r in maps}:
        selected = [r for r in maps if r['program'] == program]
        assert {r['map']: tuple(int(r[k]) for k in ('type', 'key_bytes', 'value_bytes', 'max_entries')) for r in selected} == dict(state=(2,4,40,1), journal=(2,4,24,1), hold=(2,4,32,1), report=(2,4,160,2))
        assert len(selected) == 4 and len({r['id'] for r in selected}) == 4 and all(int(r['id']) > 0 for r in selected)
    for program in {r['program'] for r in layouts}:
        members = [r for r in layouts if r['program'] == program]
        assert len(members) == 5 and {r['member']: int(r['offset']) for r in members} == dict(word0=0,word1=8,sum=16,calls=24,version=32)
        assert all(r['record_bytes'] == '40' and r['member_bytes'] == '8' for r in members)
    output['maps'].extend(dict(run=run.name, **r) for r in maps)
    output['layouts'].extend(dict(run=run.name, **r) for r in layouts)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--rejected-run', type=Path)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    output = {name: [] for name in ('cases', 'stages', 'summary', 'attempts', 'admission', 'maps', 'layouts')}
    first_native = None
    if args.rejected_run:
        run = args.rejected_run
        first_native = functional(run, 'native', output)
        assert text(run / 'compiled/control.rc.gz').strip() == '3'
        assert rows(run / 'compiled/cases.csv.gz') == []
        assert rows(run / 'compiled/stages.csv.gz') == []
        assert 'compiled controller failed' in text(run / 'failure.log.gz')
        admissions(run, output, rejected=True)
        output['attempts'].append(dict(run=run.name, mode='compiled', status='rejected_callback_context', trials=0,
            source_entries=0, writes=0, reads=0, claims=0, prefix_calls=0, prefix_applied=0,
            prefix_skipped=0, suffix_applied=0, held_prefixes=0, wrong_counter_histories=0,
            controller_rc=3, admission_error=-13, timeouts=0, errors=1))
    native = functional(args.run, 'native', output)
    compiled = functional(args.run, 'compiled', output)
    assert native == compiled
    if first_native is not None:
        assert native == first_native
    admissions(args.run, output)
    for name, records in output.items():
        write(args.out / (name+'.csv'), records)
    print('Successful pair: 128 trials / 1408 states match native/JIT; 16 progress-window corruptions per guest; 64 admits. Earlier native matches; one rejected callback context retained.')

if __name__ == '__main__':
    main()
