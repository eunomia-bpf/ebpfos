#!/usr/bin/env python3
"""Compare compiled and native state sampling across the same publication."""
import argparse
import csv
import gzip
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD, NEW, CLOSED = 0x13579bdf, 0x2468ace0, 1 << 63

def read(path):
    return gzip.decompress(path.read_bytes()).decode()

def rows(path):
    return list(csv.DictReader(io.StringIO(read(path))))

def value(seed, generation):
    return ((generation + 1) << 32) | (seed & 0xffffffff)

def write(out, name, data):
    with (out / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    cases, stages, bindings, summaries, admissions, attempts = [], [], [], [], [], []
    functional, observations = {}, {}
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert read(raw / 'insmod.rc.gz').strip() == read(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert len(verdict) == 1 and all(int(v) == 0 for v in verdict[0].values())
        records, snapshots, links = (rows(raw / (n + '.csv.gz')) for n in ('cases', 'stages', 'bindings'))
        assert len(records) == len(links) == 64 and len(snapshots) == 288
        for policy, generation in [('unchanged_open', 0), ('closed_then_reopened', 1)]:
            current = NEW if generation else OLD
            for timing in ('before_permit', 'after_permit'):
                early = timing == 'before_permit'
                selected = [r for r in records if (r['policy'], r['sample_timing']) == (policy, timing)]
                assert len(selected) == 16
                for trial, r in enumerate(selected):
                    assert r['mode'] == mode and int(r['trial']) == trial
                    seed, sampled = 0xffd000 + trial, OLD if early else current
                    expected = dict(seed=seed, state_before_release=current, sample_before_release=OLD if early else 0,
                        reads_before_release=int(early), active_before_release=0, caller_done_before_release=0,
                        waiting_sample=sampled, waiting_first=value(seed ^ sampled, generation),
                        waiting_second=value((seed+1) ^ sampled, generation), waiting_a_generation=generation,
                        waiting_b_generation=generation, waiting_stale_state=int(sampled != current), fresh_sample=current,
                        fresh_first=value((seed+1) ^ current, generation), fresh_second=value((seed+2) ^ current, generation),
                        fresh_a_generation=generation, fresh_b_generation=generation, fresh_stale_state=0,
                        final_state=current, final_reads=2, final_attempts=2, final_admitted=2, final_calls=2,
                        final_helper_calls=4, final_new_a=2*generation, final_new_b=2*generation,
                        final_denied_closed=0, final_denied_contended=0, final_cas_attempts=2,
                        final_close_calls=generation, final_open_calls=generation, final_open_errors=0,
                        final_gate=0, local_errors=0, timeouts=0, errors=0)
                    for k, v in expected.items():
                        assert int(r[k]) == v, (mode, policy, timing, trial, k, r[k], v)
                    ss = [s for s in snapshots if (s['policy'], s['sample_timing'], int(s['trial'])) == (policy, timing, trial)]
                    phases = ['read_before_permit'] + (['closed_before_publication'] if generation else []) + ['before_cas_release', 'after_cas_attempt', 'fresh_entry']
                    assert [s['phase'] for s in ss] == phases
                    for s in ss:
                        phase = s['phase']
                        completed = phase in ('after_cas_attempt', 'fresh_entry')
                        fresh = phase == 'fresh_entry'
                        reads = 2 if fresh else 1 if completed or early else 0
                        state = current if phase in ('before_cas_release', 'after_cas_attempt', 'fresh_entry') else OLD
                        sample = current if fresh else sampled if completed else OLD if early else 0
                        body_calls = 2 if fresh else int(completed)
                        expected_stage = dict(gate=CLOSED if phase == 'closed_before_publication' else 0,
                            seen_gate=0, cas_observed=0, cas_attempts=body_calls, attempts=2 if fresh else 1,
                            admitted=body_calls, calls=body_calls, helper_calls=2*body_calls,
                            new_a=generation*body_calls, new_b=generation*body_calls,
                            denied_closed=0, denied_contended=0,
                            close_calls=generation*int(phase != 'read_before_permit'),
                            open_calls=generation*int(phase in ('before_cas_release','after_cas_attempt','fresh_entry')),
                            open_errors=0, version_state=state, sampled_state=sample, state_reads=reads,
                            first=value((seed+1 if fresh else seed) ^ sample, generation) if completed else 0,
                            second=value((seed+2 if fresh else seed+1) ^ sample, generation) if completed else 0,
                            local_errors=0, timeouts=0)
                        assert s['mode'] == mode
                        for k, v in expected_stage.items():
                            assert int(s[k]) == v, (mode, policy, timing, trial, phase, k, s[k], v)
                    matching_links = [b for b in links if (b['policy'], b['sample_timing'], int(b['trial'])) == (policy, timing, trial)]
                    assert len(matching_links) == 1 and matching_links[0]['mode'] == mode
                    for k in ('a_attach', 'b_attach', 'a_close', 'b_close'):
                        assert matching_links[0][k] == ('0' if mode == 'compiled' and generation else '')
                    cases.append(dict(run=args.run.name, **r,
                        waiting_current_first=value(seed ^ current, generation),
                        waiting_current_second=value((seed+1) ^ current, generation),
                        waiting_differs_from_current_state=int(int(r['waiting_first']) != value(seed ^ current, generation))))
                summaries.append(dict(run=args.run.name, mode=mode, policy=policy, sample_timing=timing,
                    trials=16, waiting_permits=16, waiting_original_helpers=16 if not generation else 0,
                    waiting_new_helpers=16 if generation else 0,
                    waiting_stale_state=sum(int(r['waiting_stale_state']) for r in selected),
                    fresh_stale_state=0, completed_calls=32, helper_calls=64,
                    active_before_release=0, successful_candidate_links=32 if mode == 'compiled' and generation else '',
                    local_errors=0, timeouts=0, errors=0))
        stages.extend(dict(run=args.run.name, **s) for s in snapshots)
        bindings.extend(dict(run=args.run.name, **b) for b in links)
        functional[mode] = [{k: v for k, v in r.items() if k != 'mode'} for r in records]
        observations[mode] = [{k: v for k, v in s.items() if k != 'mode'} for s in snapshots]
        attempts.append(dict(run=args.run.name, mode=mode, insmod_rc=0, controller_rc=0, trials=64,
            completed_calls=128, helper_calls=256, stale_waiting_calls=16, base_recursion_misses=0 if mode == 'compiled' else '', execution_errors=0))
    assert functional['native'] == functional['compiled'] and observations['native'] == observations['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        admitted = rows(path)
        assert len(admitted) == 1 and admitted[0]['error'] == '0'
        m = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', read(raw / (program+'-verifier.log.gz')))
        assert m and m[2] == '1000000'
        sizes = rows(raw / (program+'-program.csv.gz'))
        assert len(sizes) == 1
        admissions.append(dict(run=args.run.name, program=program, error=0, processed=m[1], work_limit=m[2],
            total_states=m[3], peak_states=m[4], **sizes[0]))
    assert len(admissions) == 129
    for prefix in ('a-', 'b-'):
        group = [r for r in admissions if r['program'].startswith(prefix)]
        assert len(group) == 64
        assert len({tuple(r[k] for k in ('processed','total_states','peak_states','instructions','jit_bytes','functions')) for r in group}) == 1
    for name, data in [('cases.csv', cases), ('stages.csv', stages), ('bindings.csv', bindings),
                       ('summary.csv', summaries), ('admission.csv', admissions), ('attempts.csv', attempts)]:
        write(args.out, name, data)
    print('128 cases / 576 stages match; 16 early state samples stay old after publication per guest; 129 stock admissions.')

if __name__ == '__main__':
    main()
