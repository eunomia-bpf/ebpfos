#!/usr/bin/env python3
"""Compare owned-counter writes, published state and the unchanged history."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
INITIAL, CLOSED = 100, 1 << 63
DELTAS = (1, 3, 7, 19)

def text(path):
    return gzip.decompress(path.read_bytes()).decode()

def rows(path):
    return list(csv.DictReader(io.StringIO(text(path))))

def value(number, generation):
    return ((generation + 1) << 32) | (number & 0xffffffff)

def write(path, data):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    cases, stages, bindings, summaries, admissions, attempts = [], [], [], [], [], []
    compared = {}
    policies = ('no_publication', 'permit_count_only', 'join_caller_first')
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'insmod.rc.gz').strip() == text(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert len(verdict) == 1 and all(int(v) == 0 for v in verdict[0].values())
        cr, sr, br = [rows(raw / (name + '.csv.gz')) for name in ('cases', 'stages', 'bindings')]
        assert len(cr) == len(br) == 48 and len(sr) == 336
        for index, policy in enumerate(policies):
            published, joined, unsafe = index != 0, index == 2, index == 1
            cohort = [r for r in cr if r['policy'] == policy]
            assert len(cohort) == 16
            for trial, row in enumerate(cohort):
                delta, fresh_delta = DELTAS[trial % 4], DELTAS[trial % 4] + 2
                waiting_after = INITIAL + delta
                fresh_before = INITIAL + (0 if unsafe else delta)
                fresh_after = fresh_before + fresh_delta
                expected = dict(mode=mode, policy=policy, trial=trial, waiting_delta=delta, fresh_delta=fresh_delta,
                    waiting_id=0, waiting_before=INITIAL, waiting_after=waiting_after,
                    waiting_first=value(waiting_after, unsafe), waiting_second=value(waiting_after + 1, unsafe), waiting_generation=int(unsafe),
                    fresh_id=int(published), fresh_before=fresh_before, fresh_after=fresh_after,
                    fresh_first=value(fresh_after, published), fresh_second=value(fresh_after + 1, published), fresh_generation=int(published),
                    copied_value=INITIAL + (delta if joined else 0), removed_value=INITIAL + (delta if joined else 0) if published else 0,
                    published_after_waiting=fresh_before, published_final=fresh_after,
                    logical_final=INITIAL + delta + fresh_delta, omitted_delta=delta if unsafe else 0,
                    calls=2, helper_calls=4, errors=0, timeouts=0)
                assert row == {k: str(v) for k, v in expected.items()}, (mode, policy, trial, row)
                selected = [r for r in sr if (r['policy'], int(r['trial'])) == (policy, trial)]
                phases = ['paused', 'before_publication', 'after_publication', 'before_release', 'waiting_returned', 'fresh_returned', 'cleaned']
                assert [r['phase'] for r in selected] == phases
                for phase_index, stage in enumerate(selected):
                    complete, fresh = phase_index >= 4 or joined and phase_index >= 1, phase_index >= 5
                    calls = 2 if fresh else int(complete)
                    copied = INITIAL + (delta if joined and phase_index >= 2 else 0)
                    current = fresh_after if fresh else fresh_before if phase_index >= 4 else INITIAL + (delta if joined and phase_index >= 1 else 0)
                    before = fresh_before if fresh else INITIAL if complete else 0
                    after = fresh_after if fresh else waiting_after if complete else 0
                    generation = int(published) if fresh else int(unsafe)
                    new_calls = calls if unsafe else int(fresh and joined)
                    expected_stage = dict(mode=mode, policy=policy, trial=trial, phase=phases[phase_index], caller_done=int(complete),
                        gate=CLOSED if published and phase_index in (1, 2) else 0,
                        attempts=2 if fresh else 1, admitted=calls, calls=calls, helper_calls=2*calls,
                        local_errors=0, object_errors=0, seen_gate=0, cas_observed=0, cas_attempts=calls, denied=0,
                        close_calls=int(published and phase_index >= 1), open_calls=int(published and phase_index >= 3), open_errors=0,
                        before=before, after=after, selected_id=int(fresh and published),
                        first=value(after, generation) if complete else 0, second=value(after + 1, generation) if complete else 0,
                        new_a=new_calls, new_b=new_calls, acquires=2 if fresh else 1,
                        current_id=int(published and phase_index >= 2), current_value=current, copied_value=copied,
                        removed_id=0, removed_value=copied if published and phase_index >= 2 else 0, timeouts=0)
                    assert stage == {k: str(v) for k, v in expected_stage.items()}, (mode, policy, trial, phases[phase_index], stage)
                linked = [r for r in br if (r['policy'], int(r['trial'])) == (policy, trial)]
                assert len(linked) == 1 and linked[0]['mode'] == mode
                assert all(linked[0][k] == ('0' if mode == 'compiled' and published else '') for k in ('a_attach', 'b_attach', 'a_close', 'b_close'))
            summaries.append(dict(run=args.run.name, mode=mode, policy=policy, trials=16,
                waiting_old_object_writes=16, waiting_new_helpers=16 if unsafe else 0,
                waiting_original_helpers=0 if unsafe else 16, published_omits_waiting_write=16 if unsafe else 0,
                matches_unchanged_final=0 if unsafe else 16, completed_calls=32, helper_calls=64,
                errors=0, timeouts=0))
        baseline = {r['trial']: r for r in cr if r['policy'] == 'no_publication'}
        for row in cr:
            reference = baseline[row['trial']]
            assert row['waiting_after'] == reference['waiting_after']
            expected_difference = int(row['waiting_delta']) if row['policy'] == 'permit_count_only' else 0
            assert int(reference['published_final']) - int(row['published_final']) == expected_difference
            assert int(reference['fresh_after']) - int(row['fresh_after']) == expected_difference
        compared[mode] = [[{k: v for k, v in r.items() if k != 'mode'} for r in records] for records in (cr, sr)]
        cases.extend(dict(run=args.run.name, **r) for r in cr)
        stages.extend(dict(run=args.run.name, **r) for r in sr)
        bindings.extend(dict(run=args.run.name, **r) for r in br)
        attempts.append(dict(run=args.run.name, mode=mode, status='completed_and_extracted', trials=48,
            completed_calls=96, helper_calls=192, omitted_waiting_writes=16, controller_rc=0, errors=0, timeouts=0))
    assert compared['native'] == compared['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        admitted = rows(path)
        assert len(admitted) == 1 and admitted[0]['error'] == '0'
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', text(raw / (program + '-verifier.log.gz')))
        assert match and match[2] == '1000000'
        sizes = rows(raw / (program + '-program.csv.gz'))
        assert len(sizes) == 1 and int(sizes[0]['jit_bytes']) > 0
        admissions.append(dict(run=args.run.name, program=program, error=0, processed=match[1], work_limit=match[2],
            total_states=match[3], peak_states=match[4], **sizes[0]))
    assert len(admissions) == 65
    for prefix in ('a-', 'b-'):
        group = [r for r in admissions if r['program'].startswith(prefix)]
        assert len(group) == 32
        assert len({tuple(r[k] for k in ('processed', 'total_states', 'peak_states', 'instructions', 'jit_bytes', 'functions')) for r in group}) == 1
    for name, records in [('cases.csv', cases), ('stages.csv', stages), ('bindings.csv', bindings),
                          ('summary.csv', summaries), ('admission.csv', admissions), ('attempts.csv', attempts)]:
        write(args.out / name, records)
    print('96 case rows and 672 stage rows match; 16 omitted writes per guest, 65 stock admissions.')

if __name__ == '__main__':
    main()
