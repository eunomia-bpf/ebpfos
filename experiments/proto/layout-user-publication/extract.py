#!/usr/bin/env python3
"""Compare migration and complete versus partial layout-user publication."""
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
    policies = ('no_replacement', 'writer_only', 'reader_only', 'both_updated')
    phases = ('initialized', 'original_returned', 'migrated', 'first_publication', 'middle_returned', 'complete_publication', 'following_returned')
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert len(verdict) == 1 and all(int(v) == 0 for v in verdict[0].values())
        cases, stages, bindings = [rows(raw / (name + '.csv.gz')) for name in ('cases', 'stages', 'bindings')]
        assert len(cases) == len(bindings) == 64 and len(stages) == 448
        for index, policy in enumerate(policies):
            published, wrong_reader, wrong_writer = index != 0, index in (1,2), index == 2
            cohort = [r for r in cases if r['policy'] == policy]
            assert len(cohort) == 16
            for trial, row in enumerate(cohort):
                delta = DELTAS[trial % 4]
                second, third = delta + 2, delta + 4
                initial, marker = 100 + 13*trial, 1000 + 17*trial
                c1, c2, c3 = initial + delta, initial + delta + second, initial + delta + second + third
                mid_writer = marker + second if wrong_writer else c2
                mid_counter = c1 if wrong_writer else c2
                mid_reader = marker if index == 1 else mid_counter
                mid_marker = marker + second if wrong_writer else marker
                mid_sum = c1 + mid_writer
                final = mid_counter + third
                final_sum = mid_sum + final
                expected = dict(mode=mode, policy=policy, trial=trial, initial_counter=initial, initial_marker=marker,
                    original_delta=delta, middle_delta=second, following_delta=third,
                    middle_writer_before=marker if wrong_writer else c1, middle_writer_return=mid_writer,
                    middle_reader_counter=mid_reader, middle_reader_return=mid_reader + second + 11,
                    middle_writer_generation=int(index in (1,3)), middle_reader_generation=int(index in (2,3)),
                    middle_counter=mid_counter, middle_marker=mid_marker, middle_sum=mid_sum,
                    following_writer_before=mid_counter, following_writer_return=final, following_reader_counter=final,
                    following_reader_return=final + third + 11, following_writer_generation=int(published), following_reader_generation=int(published),
                    final_counter=final, final_marker=mid_marker, final_sum=final_sum, final_calls=3,
                    counter_shortfall=second if wrong_writer else 0, migrations=int(published), writer_calls=3, reader_calls=3, errors=0)
                assert row == {k: str(v) for k,v in expected.items()}, (mode,policy,trial,row)
                selected = [r for r in stages if (r['policy'],int(r['trial'])) == (policy,trial)]
                assert [r['phase'] for r in selected] == list(phases)
                for phase, stage in enumerate(selected):
                    calls = 0 if phase == 0 else 1 if phase < 4 else 2 if phase < 6 else 3
                    counter = initial if not calls else c1 if calls == 1 else mid_counter if calls == 2 else final
                    saved_marker = mid_marker if calls >= 2 else marker
                    total = 0 if not calls else c1 if calls == 1 else mid_sum if calls == 2 else final_sum
                    migrated = published and phase >= 2
                    before = 0 if not calls else initial if calls == 1 else marker if wrong_writer and calls == 2 else c1 if calls == 2 else mid_counter
                    after = 0 if not calls else c1 if calls == 1 else mid_writer if calls == 2 else final
                    read = 0 if not calls else c1 if calls == 1 else mid_reader if calls == 2 else final
                    amount = 0 if not calls else delta if calls == 1 else second if calls == 2 else third
                    writer_generation = int(index in (1,3)) if calls == 2 else int(published and calls == 3)
                    reader_generation = int(index in (2,3)) if calls == 2 else int(published and calls == 3)
                    expected_stage = dict(mode=mode,policy=policy,trial=trial,phase=phases[phase],layout_changed=int(migrated),
                        wire_first=saved_marker if migrated else counter,wire_second=counter if migrated else saved_marker,
                        counter=counter,marker=saved_marker,sum=total,calls=calls,
                        writer_before=before,writer_after=after,writer_return=after,reader_counter=read,
                        reader_return=read + amount + 11 if calls else 0,writer_generation=writer_generation,reader_generation=reader_generation,
                        writer_calls=calls,reader_calls=calls,migrations=int(migrated))
                    assert stage == {k:str(v) for k,v in expected_stage.items()}, (mode,policy,trial,phases[phase],stage)
                link = [r for r in bindings if (r['policy'],int(r['trial'])) == (policy,trial)]
                assert len(link) == 1 and link[0]['mode'] == mode
                link = link[0]
                assert link['first_writer'] == str(int(index in (1,3))) and link['first_reader'] == str(int(index in (2,3)))
                if mode == 'compiled' and published:
                    assert all(link[k] == '0' for k in ('writer_attach','reader_attach','writer_close','reader_close'))
                    assert int(link['original_map_id']) > 0 and link['original_map_id'] == link['writer_map_id'] == link['reader_map_id']
                else:
                    assert all(link[k] == '' for k in ('writer_attach','reader_attach','writer_close','reader_close','original_map_id','writer_map_id','reader_map_id'))
            summaries.append(dict(run=args.run.name,mode=mode,policy=policy,trials=16,completed_calls=48,helper_calls=96,
                migrations=16 if published else 0,mixed_accessor_versions=16 if index in (1,2) else 0,
                incorrect_middle_writer_returns=16 if wrong_writer else 0,incorrect_middle_reader_returns=16 if wrong_reader else 0,
                final_counter_shortfalls=16 if wrong_writer else 0,matches_final_state=0 if wrong_writer else 16,
                matches_counter_and_return_history=0 if wrong_reader else 16,errors=0))
        baseline = {r['trial']:r for r in cases if r['policy'] == 'no_replacement'}
        for row in cases:
            reference = baseline[row['trial']]
            wrong_writer = row['policy'] == 'reader_only'
            assert int(reference['final_counter']) - int(row['final_counter']) == (int(row['middle_delta']) if wrong_writer else 0)
            if row['policy'] in ('no_replacement','both_updated'):
                for k in ('middle_writer_return','middle_reader_return','following_writer_return','following_reader_return','final_counter','final_marker','final_sum'):
                    assert row[k] == reference[k],(row['policy'],k)
            if row['policy'] == 'writer_only':
                assert row['final_counter'] == reference['final_counter'] and row['final_sum'] == reference['final_sum']
                assert row['middle_reader_return'] != reference['middle_reader_return']
        compared[mode] = [[{k:v for k,v in r.items() if k != 'mode'} for r in records] for records in (cases,stages)]
        all_cases.extend(dict(run=args.run.name,**r) for r in cases)
        all_stages.extend(dict(run=args.run.name,**r) for r in stages)
        all_bindings.extend(dict(run=args.run.name,**r) for r in bindings)
        attempts.append(dict(run=args.run.name,mode=mode,status='completed_and_extracted',trials=64,completed_calls=192,helper_calls=384,
            migrations=48,incorrect_middle_reader_returns=32,final_counter_shortfalls=16,controller_rc=0,errors=0))
    assert compared['native'] == compared['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        admitted = rows(path)
        assert len(admitted) == 1 and all(int(v) == 0 for v in admitted[0].values())
        match = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',text(raw / (program + '-verifier.log.gz')))
        assert match and match[2] == '1000000'
        sizes = rows(raw / (program + '-program.csv.gz'))
        assert len(sizes) == 1 and int(sizes[0]['jit_bytes']) > 0
        admissions.append(dict(run=args.run.name,program=program,**admitted[0],processed=match[1],work_limit=match[2],
            total_states=match[3],peak_states=match[4],**sizes[0]))
    assert len(admissions) == 97
    layouts = rows(raw / 'layouts.csv.gz')
    assert len(layouts) == 388
    for program in {r['program'] for r in layouts}:
        expected = {'counter':0,'marker':8,'sum':16,'calls':24} if program == 'base' else {'marker':0,'counter':8,'sum':16,'calls':24}
        selected = [r for r in layouts if r['program'] == program]
        assert len(selected) == 4 and {r['member']:int(r['offset']) for r in selected} == expected
        assert all(r['record_bytes'] == '32' and r['member_bytes'] == '8' for r in selected)
    for name,records in [('cases.csv',all_cases),('stages.csv',all_stages),('bindings.csv',all_bindings),('summary.csv',summaries),
                         ('admission.csv',admissions),('attempts.csv',attempts),('layouts.csv',layouts)]:
        write(args.out / name,records)
    print('128 cases / 896 stages match native/JIT; 32 partial-publication read mismatches per guest; 97 stock loads.')

if __name__ == '__main__':
    main()
