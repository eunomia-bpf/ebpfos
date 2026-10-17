#!/usr/bin/env python3
"""Compare shared-map interpretations and completed helper replacement."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

DELTAS = (1, 3, 7, 19)

def text(path):
    return gzip.decompress(path.read_bytes()).decode()

def rows(path):
    return list(csv.DictReader(io.StringIO(text(path))))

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
    all_cases, all_stages, all_bindings, summaries, admissions, attempts = [], [], [], [], [], []
    compared = {}
    policies = ('no_replacement', 'compatible_shared', 'reordered_shared', 'reordered_separate')
    phases = ('initialized', 'original_returned', 'candidate_published', 'candidate_returned', 'original_restored', 'following_returned')
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert len(verdict) == 1 and all(int(v) == 0 for v in verdict[0].values())
        cases, stages, bindings = [rows(raw / (name + '.csv.gz')) for name in ('cases', 'stages', 'bindings')]
        assert len(cases) == len(bindings) == 64 and len(stages) == 384
        for index, policy in enumerate(policies):
            published, wrong, separate = index != 0, index == 2, index == 3
            cohort = [r for r in cases if r['policy'] == policy]
            assert len(cohort) == 16
            for trial, row in enumerate(cohort):
                delta = DELTAS[trial % 4]
                second, third = delta + 2, delta + 4
                initial, marker = 100 + 13*trial, 1000 + 17*trial
                c1, c2, c3 = initial + delta, initial + delta + second, initial + delta + second + third
                middle = marker + second if wrong else c2
                mid_sum = c1 + middle
                last_before = c1 if wrong else c2
                final = last_before + third
                final_sum = mid_sum + final
                expected = dict(mode=mode, policy=policy, trial=trial, original_delta=delta, candidate_delta=second, following_delta=third,
                    initial_counter=initial, initial_marker=marker, original_return=c1, candidate_before=marker if wrong else c1,
                    candidate_return=middle, candidate_counter=middle, candidate_marker=c1 if wrong else marker,
                    candidate_sum=mid_sum, candidate_calls=2, original_counter_after_candidate=c1 if wrong or separate else c2,
                    original_marker_after_candidate=marker + second if wrong else marker,
                    following_before=last_before, following_return=final, final_counter=final,
                    final_marker=marker + second if wrong else marker, final_sum=final_sum, final_calls=3,
                    marker_changed=int(wrong), counter_shortfall=second if wrong else 0, errors=0)
                assert row == {k: str(v) for k, v in expected.items()}, (mode, policy, trial, row)
                selected = [r for r in stages if (r['policy'], int(r['trial'])) == (policy, trial)]
                assert [r['phase'] for r in selected] == list(phases)
                for phase, stage in enumerate(selected):
                    calls = 0 if phase == 0 else 1 if phase < 3 else 2 if phase < 5 else 3
                    old_counter = initial if not calls else c1 if calls == 1 or wrong and phase < 5 or separate and phase == 3 else final if phase == 5 else c2
                    old_marker = marker + second if wrong and phase >= 3 else marker
                    old_sum = 0 if not calls else c1 if calls == 1 or separate and phase == 3 else final_sum if phase == 5 else mid_sum
                    old_calls = 1 if separate and phase == 3 else calls
                    old = (old_counter, old_marker, old_sum, old_calls)
                    candidate = (c2 if phase >= 3 else c1, marker, mid_sum if phase >= 3 else c1, 2 if phase >= 3 else 1) if separate and phase >= 2 else (old_marker, old_counter, old_sum, old_calls) if wrong and phase >= 2 else old
                    before = 0 if not calls else initial if calls == 1 else marker if wrong and phase < 5 else last_before if phase == 5 else c1
                    after = 0 if not calls else c1 if calls == 1 else final if phase == 5 else middle
                    expected_stage = dict(mode=mode, policy=policy, trial=trial, phase=phases[phase],
                        original_counter=old[0], original_marker=old[1], original_sum=old[2], original_calls=old[3],
                        candidate_counter=candidate[0], candidate_marker=candidate[1], candidate_sum=candidate[2], candidate_calls=candidate[3],
                        before=before, after=after, returned=after, helper_calls=calls, generation=int(published and phase in (3,4)))
                    assert stage == {k: str(v) for k, v in expected_stage.items()}, (mode, policy, trial, phases[phase], stage)
                link = [r for r in bindings if (r['policy'], int(r['trial'])) == (policy, trial)]
                assert len(link) == 1 and link[0]['mode'] == mode
                link = link[0]
                if mode == 'compiled' and published:
                    assert link['attach_error'] == link['close_error'] == '0'
                    assert int(link['original_map_id']) > 0 and int(link['candidate_map_id']) > 0
                    assert (link['original_map_id'] == link['candidate_map_id']) == (not separate)
                    assert link['shared_state_map'] == str(int(not separate))
                else:
                    assert all(link[k] == '' for k in ('attach_error','close_error','original_map_id','candidate_map_id','shared_state_map'))
            summaries.append(dict(run=args.run.name, mode=mode, policy=policy, trials=16, completed_calls=48,
                marker_changes=16 if wrong else 0, incorrect_candidate_returns=16 if wrong else 0,
                final_counter_shortfalls=16 if wrong else 0, matches_unchanged_history=0 if wrong else 16, errors=0))
        baseline = {r['trial']: r for r in cases if r['policy'] == 'no_replacement'}
        for row in cases:
            reference = baseline[row['trial']]
            wrong = row['policy'] == 'reordered_shared'
            difference = int(row['candidate_delta']) if wrong else 0
            assert int(reference['final_counter']) - int(row['final_counter']) == difference
            if not wrong:
                assert row['candidate_return'] == reference['candidate_return']
                assert row['final_sum'] == reference['final_sum'] and row['final_marker'] == reference['final_marker']
        compared[mode] = [[{k:v for k,v in r.items() if k != 'mode'} for r in records] for records in (cases,stages)]
        all_cases.extend(dict(run=args.run.name, **r) for r in cases)
        all_stages.extend(dict(run=args.run.name, **r) for r in stages)
        all_bindings.extend(dict(run=args.run.name, **r) for r in bindings)
        attempts.append(dict(run=args.run.name, mode=mode, status='completed_and_extracted', trials=64, completed_calls=192,
            incorrect_candidate_returns=16, marker_changes=16, final_counter_shortfalls=16, controller_rc=0, errors=0))
    assert compared['native'] == compared['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        admitted = rows(path)
        assert len(admitted) == 1 and all(int(v) == 0 for v in admitted[0].values())
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', text(raw / (program + '-verifier.log.gz')))
        assert match and match[2] == '1000000'
        sizes = rows(raw / (program + '-program.csv.gz'))
        assert len(sizes) == 1 and int(sizes[0]['jit_bytes']) > 0
        admissions.append(dict(run=args.run.name, program=program, **admitted[0], processed=match[1], work_limit=match[2],
            total_states=match[3], peak_states=match[4], **sizes[0]))
    assert len(admissions) == 49
    layouts = rows(raw / 'layouts.csv.gz')
    assert len(layouts) == 196
    for program in {r['program'] for r in layouts}:
        expected = {'counter':0,'marker':8,'sum':16,'calls':24} if program == 'base' or program.startswith('1-') else {'marker':0,'counter':8,'sum':16,'calls':24}
        selected = [r for r in layouts if r['program'] == program]
        assert len(selected) == 4 and {r['member']:int(r['offset']) for r in selected} == expected
        assert all(r['record_bytes'] == '32' and r['member_bytes'] == '8' for r in selected)
    for name, records in [('cases.csv',all_cases),('stages.csv',all_stages),('bindings.csv',all_bindings),
                          ('summary.csv',summaries),('admission.csv',admissions),('attempts.csv',attempts),('layouts.csv',layouts)]:
        write(args.out / name, records)
    print('128 cases / 768 stages match native/JIT; 16 shared-layout mismatches each, 49 stock admissions.')

if __name__ == '__main__':
    main()
