#!/usr/bin/env python3
"""Check complete native/JIT values and publication stages; extract small CSVs."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD, NEW, MUTATED, MASK, CLOSED = 0x13579bdf, 0x2468ace0, 0x3579bdf1, 0x55aa55aa, 1 << 63

def text(path):
    return gzip.decompress(path.read_bytes()).decode()

def rows(path):
    return list(csv.DictReader(io.StringIO(text(path))))

def value(seed):
    return (2 << 32) | (seed & 0xffffffff)

def write(path, data):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--failed', type=Path)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    cases, stages, bindings, summaries, admissions, attempts = [], [], [], [], [], []
    compared = {}
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert text(raw / 'insmod.rc.gz').strip() == text(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert len(verdict) == 1 and all(int(v) == 0 for v in verdict[0].values())
        cr, sr, br = [rows(raw / (name + '.csv.gz')) for name in ('cases', 'stages', 'bindings')]
        assert len(cr) == len(br) == 64 and len(sr) == 448
        for order in ('after_pause', 'across_pause'):
            split = order == 'across_pause'
            for policy in ('replace_only', 'replace_and_mutate_old'):
                mutate = policy == 'replace_and_mutate_old'
                cohort = [r for r in cr if (r['policy'], r['read_order']) == (policy, order)]
                assert len(cohort) == 16
                for trial, row in enumerate(cohort):
                    seed = 0xee0000 + trial
                    left, right = MUTATED if mutate and not split else OLD, (MUTATED if mutate else OLD) ^ MASK
                    expected = dict(mode=mode, policy=policy, read_order=order, trial=trial, seed=seed,
                        waiting_id=0, waiting_left=left, waiting_right=right, waiting_pair_valid=int(not (mutate and split)),
                        waiting_first=value(seed ^ left), waiting_second=value((seed + 1) ^ right),
                        fresh_id=1, fresh_left=NEW, fresh_right=NEW ^ MASK, fresh_pair_valid=1,
                        fresh_first=value((seed + 1) ^ NEW), fresh_second=value((seed + 2) ^ (NEW ^ MASK)),
                        calls=2, helper_calls=4, errors=0, timeouts=0)
                    assert row == {k: str(v) for k, v in expected.items()}, (mode, policy, order, trial, row)
                    selected = [r for r in sr if (r['policy'], r['read_order'], int(r['trial'])) == (policy, order, trial)]
                    phases = ['paused', 'closed', 'published_closed', 'reopened', 'waiting_returned', 'fresh_returned', 'cleaned']
                    assert [r['phase'] for r in selected] == phases
                    for index, stage in enumerate(selected):
                        complete, fresh = index >= 4, index >= 5
                        calls = 2 if fresh else int(complete)
                        x = NEW if fresh else left if complete else OLD if split else 0
                        y = NEW ^ MASK if fresh else right if complete else 0
                        expected_stage = dict(mode=mode, policy=policy, read_order=order, trial=trial, phase=phases[index],
                            gate=CLOSED if index in (1, 2) else 0, attempts=2 if fresh else 1,
                            admitted=calls, calls=calls, helper_calls=2*calls, local_errors=0, object_errors=0,
                            seen_gate=0, cas_observed=0, cas_attempts=calls, denied=0, close_calls=int(index >= 1),
                            open_calls=int(index >= 3), open_errors=0, left=x, right=y, selected_id=int(fresh),
                            first=value((seed + int(fresh)) ^ x) if complete else 0,
                            second=value((seed + 1 + int(fresh)) ^ y) if complete else 0,
                            new_a=calls, new_b=calls, acquires=2 if fresh else 1, removed_id=0,
                            removed_left_before=OLD if index >= 2 else 0,
                            removed_right_before=OLD ^ MASK if index >= 2 else 0,
                            removed_left_after=(MUTATED if mutate else OLD) if index >= 2 else 0,
                            removed_right_after=(MUTATED if mutate else OLD) ^ MASK if index >= 2 else 0, timeouts=0)
                        assert stage == {k: str(v) for k, v in expected_stage.items()}, (mode, policy, order, trial, phases[index], stage)
                    linked = [r for r in br if (r['policy'], r['read_order'], int(r['trial'])) == (policy, order, trial)]
                    assert len(linked) == 1 and linked[0]['mode'] == mode
                    assert all(linked[0][k] == ('0' if mode == 'compiled' else '') for k in ('a_attach', 'b_attach', 'a_close', 'b_close'))
                summaries.append(dict(run=args.run.name, mode=mode, policy=policy, read_order=order,
                    trials=16, old_objects_read=16, mixed_pairs=16 if mutate and split else 0,
                    wholly_updated_old_pairs=16 if mutate and not split else 0,
                    original_old_pairs=16 if not mutate else 0, fresh_current_pairs=16,
                    new_helper_calls=64, completed_calls=32, errors=0, timeouts=0))
        compared[mode] = [[{k: v for k, v in r.items() if k != 'mode'} for r in records] for records in (cr, sr)]
        cases.extend(dict(run=args.run.name, **r) for r in cr)
        stages.extend(dict(run=args.run.name, **r) for r in sr)
        bindings.extend(dict(run=args.run.name, **r) for r in br)
        attempts.append(dict(run=args.run.name, mode=mode, status='completed_and_extracted', trials=64,
            completed_calls=128, helper_calls=256, mixed_pairs=16, controller_rc=0, errors=0, timeouts=0))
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
    assert len(admissions) == 129
    for prefix in ('a-', 'b-'):
        group = [r for r in admissions if r['program'].startswith(prefix)]
        assert len(group) == 64
        assert len({tuple(r[k] for k in ('processed', 'total_states', 'peak_states', 'instructions', 'jit_bytes', 'functions')) for r in group}) == 1
    if args.failed:
        assert 'symbol' in text(args.failed / 'component-build.log.gz') and 'already defined' in text(args.failed / 'component-build.log.gz')
        assert not (args.failed / 'native').exists() and not (args.failed / 'compiled').exists()
        attempts.insert(0, dict(run=args.failed.name, mode='host', status='license_symbol_collision', trials=0,
            completed_calls=0, helper_calls=0, mixed_pairs='', controller_rc='', errors='', timeouts=''))
    for name, records in [('cases.csv', cases), ('stages.csv', stages), ('bindings.csv', bindings),
                          ('summary.csv', summaries), ('admission.csv', admissions), ('attempts.csv', attempts)]:
        write(args.out / name, records)
    print('128 case rows and 896 stage rows match; 16 mixed pairs per guest, 129 stock admissions.')

if __name__ == '__main__':
    main()
