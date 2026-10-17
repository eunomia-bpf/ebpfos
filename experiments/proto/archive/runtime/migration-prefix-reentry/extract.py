#!/usr/bin/env python3
"""Independently calculate every split-migration state and extract results."""
import argparse
import csv
import gzip
import io
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'resume_suffix', 'restart_prefix', 'phase_checked_prefix')
PHASES = ('initialized', 'original_returned', 'owner_claimed', 'visitor_claimed', 'prefix_returned',
          'during_copy_access', 'prefix_reentered', 'suffix_returned', 'after_copy_access',
          'following_returned', 'final_access')
DELTAS = (1, 3, 7, 19)
REPORT_FIELDS = ('operation', 'execution_cpu', 'returned', 'version_seen', 'claim_previous',
                 'claim_won', 'claims', 'prefix_calls', 'prefix_applied', 'prefix_skipped',
                 'suffix_calls', 'suffix_applied', 'publish_previous', 'read_value', 'read_return',
                 'reads', 'deferred', 'write_before', 'write_return', 'writes')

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
    parser.add_argument('--failed-run', type=Path, action='append', default=[])
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    output = {name: [] for name in ('cases', 'stages', 'summary', 'attempts', 'admission', 'maps', 'layouts')}
    for failed in args.failed_run:
        log = text(failed / 'component-build.log.gz')
        assert json.loads(log.splitlines()[0])['rc'] == 1
        assert "'bpf/bpf_helpers.h' file not found" in log
        assert 'component-build' in text(failed / 'failure.log.gz')
        assert not (failed / 'native-command.json.gz').exists() and not (failed / 'compiled-command.json.gz').exists()
        output['attempts'].append(dict(run=failed.name, mode='host', status='build_failed_missing_helper_header',
            trials=0, source_entries=0, writes=0, reads=0, claims=0, prefix_calls=0, prefix_applied=0,
            prefix_skipped=0, suffix_applied=0, wrong_counter_histories=0, build_rc=1, controller_rc='', errors=1))
    compared = {}
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'control.rc.gz').strip() == '0'
        assert rows(raw / 'verdict.csv.gz') == [dict(failures='0', recursion_misses='0', source_entries='544')]
        cases, stages = rows(raw / 'cases.csv.gz'), rows(raw / 'stages.csv.gz')
        assert len(cases) == 64 and len(stages) == 1408
        for policy, label in enumerate(POLICIES):
            cohort = [r for r in cases if r['policy'] == label]
            assert len(cohort) == 16
            for trial, row in enumerate(cohort):
                initial, marker = 100 + 13*trial, 1000 + 17*trial
                delta = DELTAS[trial % 4]
                following, bias = delta + 2, delta + 13
                c1 = initial + delta
                wrong = policy == 2
                migrated_counter = marker if wrong else c1
                final_counter = migrated_counter + following
                saved = migrated_counter if policy else 0
                equal(row, dict(mode=mode, policy=label, trial=trial, initial_counter=initial,
                    initial_marker=marker, original_delta=delta, following_delta=following, bias=bias,
                    original_return=c1, owner_claim_previous=0, owner_claim_won=int(policy != 0),
                    visitor_claim_previous=int(policy != 0), visitor_claim_won=0, first_prefix_return=c1 if policy else 0,
                    during_read_value=0 if policy else c1, during_read_return=0 if policy else c1+bias,
                    during_deferred=int(policy != 0), reentry_return=marker if wrong else 0,
                    reentry_tag_seen=int(policy >= 2), reentry_phase=int(policy != 0), reentry_saved_counter=saved,
                    suffix_return=int(policy != 0), after_read_value=migrated_counter, after_read_return=migrated_counter+bias,
                    following_write_before=migrated_counter, following_write_return=final_counter,
                    following_returned=final_counter, final_read_value=final_counter, final_read_return=final_counter+bias,
                    final_counter=final_counter, final_marker=marker, final_sum=c1+final_counter, final_calls=2,
                    final_tag=2 if policy else 0, saved_counter=saved, progress_phase=2 if policy else 0,
                    owner_claims=int(policy != 0), visitor_claims=int(policy != 0), prefix_calls=2 if policy >= 2 else int(policy != 0),
                    prefix_applied=2 if wrong else int(policy != 0), prefix_skipped=int(policy == 3),
                    suffix_calls=int(policy != 0), suffix_applied=int(policy != 0), publish_previous=int(policy != 0),
                    reader_calls=3, writer_calls=2, source_entries=10 if policy >= 2 else 9 if policy else 5, errors=0))
                selected = [r for r in stages if (r['policy'], int(r['trial'])) == (label, trial)]
                assert [(r['phase'], int(r['actor'])) for r in selected] == [(p, a) for p in PHASES for a in (0, 1)]
                for phase, name in enumerate(PHASES):
                    tag = 0 if not policy or phase < 2 else 1 if phase < 7 else 2
                    word0 = marker if policy and phase >= 4 else initial if phase == 0 else final_counter if phase >= 9 else c1
                    word1 = marker if not policy or phase < 7 else final_counter if phase >= 9 else migrated_counter
                    journal_saved = 0 if not policy or phase < 4 else marker if wrong and phase >= 6 else c1
                    journal_phase = 0 if not policy or phase < 4 else 1 if phase < 7 else 2
                    for actor in (0, 1):
                        report = dict.fromkeys(REPORT_FIELDS, 0)
                        if actor == 0 and phase >= 1:
                            report.update(operation=1, execution_cpu=2, returned=c1,
                                          write_before=initial, write_return=c1, writes=1)
                            if policy and phase >= 2:
                                report.update(operation=2, returned=0, claim_previous=0, claim_won=1, claims=1)
                            if policy and phase >= 4:
                                report.update(operation=4, returned=c1, version_seen=1, prefix_calls=1, prefix_applied=1)
                            if policy >= 2 and phase >= 6:
                                report.update(returned=marker if wrong else 0, prefix_calls=2,
                                              prefix_applied=2 if wrong else 1, prefix_skipped=int(policy == 3))
                            if policy and phase >= 7:
                                report.update(operation=5, returned=1, suffix_calls=1, suffix_applied=1, publish_previous=1)
                            if phase >= 9:
                                report.update(operation=1, returned=final_counter, version_seen=tag,
                                              write_before=migrated_counter, write_return=final_counter, writes=2)
                        if actor == 1:
                            if policy and phase >= 3:
                                report.update(operation=2, execution_cpu=1, returned=1, version_seen=1,
                                              claim_previous=1, claim_won=0, claims=1)
                            if phase >= 5:
                                report.update(operation=3, execution_cpu=1, returned=0 if policy else c1+bias,
                                              version_seen=1 if policy else 0, read_value=0 if policy else c1,
                                              read_return=0 if policy else c1+bias, reads=1, deferred=int(policy != 0))
                            if phase >= 8:
                                report.update(returned=migrated_counter+bias, version_seen=tag,
                                              read_value=migrated_counter, read_return=migrated_counter+bias, reads=2)
                            if phase >= 10:
                                report.update(returned=final_counter+bias, read_value=final_counter,
                                              read_return=final_counter+bias, reads=3)
                        equal(selected[2*phase + actor], dict(mode=mode, policy=label, trial=trial, phase=name,
                            actor=actor, word0=word0, word1=word1,
                            sum=0 if phase == 0 else c1 if phase < 9 else c1+final_counter,
                            calls=0 if phase == 0 else 1 if phase < 9 else 2, version=tag,
                            saved_counter=journal_saved, progress_phase=journal_phase, **report))
            output['summary'].append(dict(run=args.run.name, mode=mode, policy=label, trials=16,
                source_entries=160 if policy >= 2 else 144 if policy else 80, writes=32, reads=48,
                claims=32 if policy else 0, claim_winners=16 if policy else 0, claim_losers=16 if policy else 0,
                prefix_calls=32 if policy >= 2 else 16 if policy else 0,
                prefix_applied=32 if policy == 2 else 16 if policy else 0,
                prefix_skipped=16 if policy == 3 else 0, suffix_applied=16 if policy else 0,
                deferred_reads=16 if policy else 0, saved_counter_overwritten=16 if policy == 2 else 0,
                wrong_counter_histories=16 if policy == 2 else 0, final_states_matching_baseline=0 if policy == 2 else 16, errors=0))
        baseline = {r['trial']: r for r in cases if r['policy'] == 'no_migration'}
        for row in cases:
            reference = baseline[row['trial']]
            for field in ('original_return', 'final_marker', 'final_calls'):
                assert row[field] == reference[field], (row, field)
            for field in ('after_read_value', 'after_read_return', 'following_write_before', 'following_write_return',
                          'following_returned', 'final_read_value', 'final_read_return', 'final_counter', 'final_sum'):
                assert (row[field] != reference[field]) == (row['policy'] == 'restart_prefix'), (row, field)
        compared[mode] = [[{k:v for k,v in row.items() if k != 'mode'} for row in data] for data in (cases, stages)]
        output['cases'].extend(dict(run=args.run.name, **r) for r in cases)
        output['stages'].extend(dict(run=args.run.name, **r) for r in stages)
        output['attempts'].append(dict(run=args.run.name, mode=mode, status='completed_and_extracted',
            trials=64, source_entries=544, writes=128, reads=192, claims=96, prefix_calls=80, prefix_applied=64,
            prefix_skipped=16, suffix_applied=48, wrong_counter_histories=16, build_rc=0, controller_rc=0, errors=0))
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
    assert len(maps) == 192 and len(layouts) == 320
    for program in {r['program'] for r in maps}:
        selected = [r for r in maps if r['program'] == program]
        assert {r['map']: tuple(int(r[k]) for k in ('type', 'key_bytes', 'value_bytes', 'max_entries')) for r in selected} == dict(state=(2,4,40,1), journal=(2,4,16,1), report=(2,4,160,2))
        assert len(selected) == 3 and len({r['id'] for r in selected}) == 3 and all(int(r['id']) > 0 for r in selected)
        members = [r for r in layouts if r['program'] == program]
        assert len(members) == 5 and {r['member']: int(r['offset']) for r in members} == dict(word0=0,word1=8,sum=16,calls=24,version=32)
        assert all(r['record_bytes'] == '40' and r['member_bytes'] == '8' for r in members)
    output['maps'] = [dict(run=args.run.name, **r) for r in maps]
    output['layouts'] = [dict(run=args.run.name, **r) for r in layouts]
    for name, records in output.items():
        write(args.out / (name+'.csv'), records)
    print('128 trials / 2816 states match native/JIT; 16 restarted prefixes destroy the saved counter per guest; 64 stock admissions.')

if __name__ == '__main__':
    main()
