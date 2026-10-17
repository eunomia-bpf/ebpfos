#!/usr/bin/env python3
"""Check independently calculated field values and extract native/JIT results."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ('no_migration', 'ready_at_claim', 'busy_until_copy')
PHASES = ('initialized', 'original_returned', 'owner_claimed', 'visitor_claimed',
          'before_copy_access', 'copy_returned', 'after_copy_access', 'following_returned')
DELTAS = (1, 3, 7, 19)
REPORT_FIELDS = ('operation', 'execution_cpu', 'returned', 'version_seen', 'claim_previous',
                 'claim_won', 'claims', 'copies', 'publish_previous', 'read_value',
                 'read_return', 'reads', 'deferred', 'write_before', 'write_return', 'writes')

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
        assert rows(raw / 'verdict.csv.gz') == [dict(failures='0', recursion_misses='0', source_entries='288')]
        cases, stages = rows(raw / 'cases.csv.gz'), rows(raw / 'stages.csv.gz')
        assert len(cases) == 48 and len(stages) == 768
        for policy, label in enumerate(POLICIES):
            cohort = [row for row in cases if row['policy'] == label]
            assert len(cohort) == 16
            target = 2 if policy == 1 else 1 if policy == 2 else 0
            for trial, row in enumerate(cohort):
                initial, marker = 100 + 13*trial, 1000 + 17*trial
                delta = DELTAS[trial % 4]
                following, bias = delta + 2, delta + 13
                c1, c2 = initial + delta, initial + delta + following
                before = marker if policy == 1 else 0 if policy == 2 else c1
                before_return = 0 if policy == 2 else before + bias
                equal(row, dict(mode=mode, policy=label, trial=trial, initial_counter=initial,
                    initial_marker=marker, original_delta=delta, following_delta=following, bias=bias,
                    original_return=c1, owner_claim_previous=0, owner_claim_won=int(policy != 0),
                    visitor_claim_previous=target, visitor_claim_won=0, before_tag=target,
                    before_read_value=before, before_read_return=before_return, before_returned=before_return,
                    before_deferred=int(policy == 2), publish_previous=target, publish_return=target,
                    final_tag=2 if policy else 0, after_read_value=c1, after_read_return=c1+bias,
                    after_returned=c1+bias, after_deferred=int(policy == 2), following_write_before=c1,
                    following_write_return=c2, following_returned=c2, final_counter=c2, final_marker=marker,
                    final_sum=c1+c2, final_calls=2, owner_claims=int(policy != 0), visitor_claims=int(policy != 0),
                    copies=int(policy != 0), reader_calls=2, writer_calls=2, source_entries=7 if policy else 4, errors=0))
                selected = [r for r in stages if (r['policy'], int(r['trial'])) == (label, trial)]
                assert [(r['phase'], int(r['actor'])) for r in selected] == [(p, a) for p in PHASES for a in (0, 1)]
                for phase, name in enumerate(PHASES):
                    transferred = bool(policy and phase >= 5)
                    counter = initial if phase == 0 else c2 if phase == 7 else c1
                    tag = 0 if not policy or phase < 2 else 2 if phase >= 5 else target
                    for actor in (0, 1):
                        report = dict.fromkeys(REPORT_FIELDS, 0)
                        if actor == 0 and phase >= 1:
                            report.update(operation=1, execution_cpu=2, returned=c1, version_seen=0,
                                          write_before=initial, write_return=c1, writes=1)
                            if policy and phase >= 2:
                                report.update(operation=2, returned=0, claim_previous=0, claim_won=1, claims=1)
                            if policy and phase >= 5:
                                report.update(operation=4, returned=target, version_seen=target,
                                              copies=1, publish_previous=target)
                            if phase == 7:
                                report.update(operation=1, returned=c2, version_seen=tag,
                                              write_before=c1, write_return=c2, writes=2)
                        if actor == 1:
                            if policy and phase >= 3:
                                report.update(operation=2, execution_cpu=1, returned=target, version_seen=target,
                                              claim_previous=target, claim_won=0, claims=1)
                            if phase >= 4:
                                report.update(operation=3, execution_cpu=1, returned=before_return,
                                              version_seen=target, read_value=before, read_return=before_return,
                                              reads=1, deferred=int(policy == 2))
                            if phase >= 6:
                                report.update(returned=c1+bias, version_seen=tag, read_value=c1,
                                              read_return=c1+bias, reads=2)
                        equal(selected[2*phase + actor], dict(mode=mode, policy=label, trial=trial, phase=name,
                            actor=actor, transferred=int(transferred), word0=marker if transferred else counter,
                            word1=counter if transferred else marker, counter=counter, marker=marker,
                            sum=0 if phase == 0 else c1+c2 if phase == 7 else c1,
                            calls=0 if phase == 0 else 2 if phase == 7 else 1, version=tag, **report))
            output['summary'].append(dict(run=args.run.name, mode=mode, policy=label, trials=16,
                source_entries=112 if policy else 64, writes=32, reads=32, claims=32 if policy else 0,
                claim_winners=16 if policy else 0, claim_losers=16 if policy else 0, copies=16 if policy else 0,
                premature_wrong_reads=16 if policy == 1 else 0, deferred_reads=16 if policy == 2 else 0,
                correct_post_copy_reads=16, final_states_matching_baseline=16, errors=0))
        baseline = {r['trial']: r for r in cases if r['policy'] == 'no_migration'}
        for row in cases:
            reference = baseline[row['trial']]
            for field in ('original_return', 'after_read_value', 'after_read_return', 'after_returned',
                          'following_write_before', 'following_write_return', 'following_returned',
                          'final_counter', 'final_marker', 'final_sum', 'final_calls'):
                assert row[field] == reference[field], (row, field)
            assert (row['before_read_return'] == reference['before_read_return']) == (row['policy'] == 'no_migration')
        compared[mode] = [[{k:v for k,v in row.items() if k != 'mode'} for row in data] for data in (cases, stages)]
        output['cases'].extend(dict(run=args.run.name, **r) for r in cases)
        output['stages'].extend(dict(run=args.run.name, **r) for r in stages)
        output['attempts'].append(dict(run=args.run.name, mode=mode, status='completed_and_extracted',
            trials=48, source_entries=288, writes=96, reads=96, claims=64, claim_winners=32,
            claim_losers=32, copies=32, premature_wrong_reads=16, deferred_reads=16, controller_rc=0, errors=0))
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
    assert len(output['admission']) == 48
    maps, layouts = rows(raw / 'maps.csv.gz'), rows(raw / 'layouts.csv.gz')
    assert len(maps) == 96 and len(layouts) == 240
    for program in {r['program'] for r in maps}:
        selected = [r for r in maps if r['program'] == program]
        assert {r['map']: tuple(int(r[k]) for k in ('type', 'key_bytes', 'value_bytes', 'max_entries')) for r in selected} == dict(state=(2,4,40,1), report=(2,4,128,2))
        assert len(selected) == 2 and len({r['id'] for r in selected}) == 2 and all(int(r['id']) > 0 for r in selected)
        members = [r for r in layouts if r['program'] == program]
        assert len(members) == 5 and {r['member']: int(r['offset']) for r in members} == dict(word0=0,word1=8,sum=16,calls=24,version=32)
        assert all(r['record_bytes'] == '40' and r['member_bytes'] == '8' for r in members)
    output['maps'] = [dict(run=args.run.name, **r) for r in maps]
    output['layouts'] = [dict(run=args.run.name, **r) for r in layouts]
    for name, records in output.items():
        write(args.out / (name+'.csv'), records)
    print('96 trials / 1536 states match native/JIT; 16 premature wrong reads and 16 deferred reads per guest; 48 stock admissions.')

if __name__ == '__main__':
    main()
