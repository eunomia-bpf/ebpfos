#!/usr/bin/env python3
"""Compare owned references, consumed values and final-release observations."""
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

def normalize(row):
    # Keep consumed values distinct from acquired object references.
    aliases = {'final_reads':'final_acquires',
        'acquires_before_release':'acquires_before_release','sample_before_release':'value_before_release',
        'sampled_state':'last_read_value','waiting_sample':'waiting_value','fresh_sample':'fresh_value',
        'waiting_stale_state':'waiting_old_object_after_publication'}
    return {aliases.get(k,k):v for k,v in row.items()}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=HERE)
    parser.add_argument('--history', type=Path, nargs='*', default=[])
    args = parser.parse_args()
    cases, stages, bindings, summaries, admissions, attempts, lifetimes = [], [], [], [], [], [], []
    functional, observations, lifecycle = {}, {}, {}
    for mode in ('native', 'compiled'):
        raw = args.run / mode
        assert read(raw / 'insmod.rc.gz').strip() == read(raw / 'control.rc.gz').strip() == '0'
        verdict = rows(raw / 'verdict.csv.gz')
        assert len(verdict) == 1 and all(int(v) == 0 for v in verdict[0].values())
        records, snapshots, links = (rows(raw / (n + '.csv.gz')) for n in ('cases', 'stages', 'bindings'))
        life_rows = rows(raw / "lifetimes.csv.gz")
        assert len(records) == len(links) == 64 and len(snapshots) == len(life_rows) == 352
        for policy, generation in [('unchanged_open', 0), ('closed_then_reopened', 1)]:
            current = NEW if generation else OLD
            for timing in ('before_permit', 'after_permit'):
                early = timing == 'before_permit'
                selected = [r for r in records if (r['policy'], r['acquire_timing']) == (policy, timing)]
                assert len(selected) == 16
                for trial, r in enumerate(selected):
                    assert r['mode'] == mode and int(r['trial']) == trial
                    seed, sampled = 0xffd000 + trial, OLD if early else current
                    expected = dict(seed=seed, state_before_release=current, sample_before_release=0,
                        acquires_before_release=int(early), active_before_release=0, caller_done_before_release=0,
                        waiting_sample=sampled, waiting_first=value(seed ^ sampled, generation),
                        waiting_second=value((seed+1) ^ sampled, generation), waiting_a_generation=generation,
                        waiting_b_generation=generation, waiting_stale_state=int(sampled != current), fresh_sample=current,
                        fresh_first=value((seed+1) ^ current, generation), fresh_second=value((seed+2) ^ current, generation),
                        fresh_a_generation=generation, fresh_b_generation=generation, fresh_stale_state=0,
                        final_state=current, final_reads=2, final_attempts=2, final_admitted=2, final_calls=2,
                        final_helper_calls=4, final_new_a=2*generation, final_new_b=2*generation,
                        final_denied_closed=0, final_denied_contended=0, final_cas_attempts=2,
                        final_close_calls=generation, final_open_calls=generation, final_open_errors=0,
                        final_gate=0, local_errors=0, timeouts=0, errors=0,
                        waiting_id=int(generation and not early), fresh_id=generation, object_errors=0,
                        owner_removed_id=0, owner_removed_value=OLD if generation else 0)
                    for k, v in expected.items():
                        assert int(r[k]) == v, (mode, policy, timing, trial, k, r[k], v)
                    ss = [s for s in snapshots if (s['policy'], s['acquire_timing'], int(s['trial'])) == (policy, timing, trial)]
                    phases = ['read_before_permit'] + (['closed_before_publication'] if generation else []) + ['before_cas_release', 'after_cas_attempt', 'fresh_entry', 'after_owner_cleanup']
                    assert [s['phase'] for s in ss] == phases
                    for s in ss:
                        phase = s['phase']
                        completed = phase in ('after_cas_attempt', 'fresh_entry', 'after_owner_cleanup')
                        fresh = phase in ('fresh_entry', 'after_owner_cleanup')
                        reads = 2 if fresh else 1 if completed or early else 0
                        state = current if phase in ('before_cas_release', 'after_cas_attempt', 'fresh_entry', 'after_owner_cleanup') else OLD
                        sample = current if fresh else sampled if completed else 0
                        body_calls = 2 if fresh else int(completed)
                        expected_stage = dict(gate=CLOSED if phase == 'closed_before_publication' else 0,
                            seen_gate=0, cas_observed=0, cas_attempts=body_calls, attempts=2 if fresh else 1,
                            admitted=body_calls, calls=body_calls, helper_calls=2*body_calls,
                            new_a=generation*body_calls, new_b=generation*body_calls,
                            denied_closed=0, denied_contended=0,
                            close_calls=generation*int(phase != 'read_before_permit'),
                            open_calls=generation*int(phase in ('before_cas_release','after_cas_attempt','fresh_entry','after_owner_cleanup')),
                            open_errors=0, version_state=state, sampled_state=sample, object_acquires=reads,
                            first=value((seed+1 if fresh else seed) ^ sample, generation) if completed else 0,
                            second=value((seed+2 if fresh else seed+1) ^ sample, generation) if completed else 0,
                            local_errors=0, timeouts=0)
                        assert s['mode'] == mode
                        for k, v in expected_stage.items():
                            assert int(s[k]) == v, (mode, policy, timing, trial, phase, k, s[k], v)
                    ll = [s for s in life_rows if (s['policy'], s['acquire_timing'], int(s['trial'])) == (policy, timing, trial)]
                    assert [s['phase'] for s in ll] == phases
                    for w in ll:
                        phase = w['phase']
                        published = generation and phase in ('before_cas_release','after_cas_attempt','fresh_entry','after_owner_cleanup')
                        waiting_done = phase in ('after_cas_attempt','fresh_entry','after_owner_cleanup')
                        fresh_done = phase in ('fresh_entry','after_owner_cleanup')
                        cleanup = phase == 'after_owner_cleanup'
                        old_acquires = (int(early or waiting_done) + int(fresh_done)) if not generation else int(early)
                        new_acquires = (int(waiting_done and not early)+int(fresh_done)) if generation else 0
                        expected_life = dict(old_acquires=old_acquires, new_acquires=new_acquires,
                            old_drop_two=old_acquires if not generation and waiting_done else int(published and early),
                            old_drop_one=int(cleanup) if not generation else int(published and (not early or waiting_done)),
                            new_drop_two=new_acquires, new_drop_one=int(cleanup and generation),
                            old_final=int(cleanup) if not generation else int(published and (not early or waiting_done)),
                            new_final=int(cleanup and generation), old_final_before_release=int(published and not early),
                            new_final_before_release=0, missed=0)
                        # An early reference has not been dropped while the caller is still paused.
                        if not waiting_done:
                            expected_life['old_drop_two'] = int(published and early)
                            expected_life['new_drop_two'] = 0
                        for k,v in expected_life.items():
                            assert int(w[k]) == v, (mode,policy,timing,trial,phase,k,w[k],v)
                    matching_links = [b for b in links if (b['policy'], b['acquire_timing'], int(b['trial'])) == (policy, timing, trial)]
                    assert len(matching_links) == 1 and matching_links[0]['mode'] == mode
                    for k in ('a_attach', 'b_attach', 'a_close', 'b_close'):
                        assert matching_links[0][k] == ('0' if mode == 'compiled' and generation else '')
                    cases.append(dict(run=args.run.name, **normalize(r),
                        waiting_current_first=value(seed ^ current, generation),
                        waiting_current_second=value((seed+1) ^ current, generation),
                        waiting_differs_from_current_state=int(int(r['waiting_first']) != value(seed ^ current, generation))))
                summaries.append(dict(run=args.run.name, mode=mode, policy=policy, acquire_timing=timing,
                    trials=16, waiting_permits=16, waiting_original_helpers=16 if not generation else 0,
                    waiting_new_helpers=16 if generation else 0,
                    waiting_old_object_after_publication=sum(int(r['waiting_stale_state']) for r in selected),
                    fresh_stale_state=0, completed_calls=32, helper_calls=64,
                    active_before_release=0, successful_candidate_links=32 if mode == 'compiled' and generation else '',
                    local_errors=0, timeouts=0, errors=0))
        stages.extend(dict(run=args.run.name, **normalize(s)) for s in snapshots)
        bindings.extend(dict(run=args.run.name, **normalize(b)) for b in links)
        lifetimes.extend(dict(run=args.run.name, **normalize(b)) for b in life_rows)
        functional[mode] = [{k: v for k, v in r.items() if k != 'mode'} for r in records]
        observations[mode] = [{k: v for k, v in s.items() if k != 'mode'} for s in snapshots]
        lifecycle[mode] = [{k: v for k, v in s.items() if k != 'mode'} for s in life_rows]
        attempts.append(dict(run=args.run.name, mode=mode, insmod_rc=0, controller_rc=0, trials=64,
            completed_calls=128, helper_calls=256, stale_waiting_calls=16, base_recursion_misses=0 if mode == 'compiled' else '', execution_errors=0))
    assert functional['native'] == functional['compiled'] and observations['native'] == observations['compiled'] and lifecycle['native'] == lifecycle['compiled']
    raw = args.run / 'compiled'
    for path in sorted(raw.glob('*-admission.csv.gz')):
        program = path.name.removesuffix('-admission.csv.gz')
        if program == 'leaked-reference':
            continue
        admitted = rows(path)
        assert len(admitted) == 1 and admitted[0]['error'] == '0'
        m = re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)', read(raw / (program+'-verifier.log.gz')))
        assert m and m[2] == '1000000'
        sizes = rows(raw / (program+'-program.csv.gz'))
        assert len(sizes) == 1
        admissions.append(dict(run=args.run.name, program=program, error=0, processed=m[1], work_limit=m[2],
            total_states=m[3], peak_states=m[4], **sizes[0]))
    assert len(admissions) == 130
    for prefix in ('a-', 'b-'):
        group = [r for r in admissions if r['program'].startswith(prefix)]
        assert len(group) == 64
        assert len({tuple(r[k] for k in ('processed','total_states','peak_states','instructions','jit_bytes','functions')) for r in group}) == 1
    negative = rows(raw / 'leaked-reference-admission.csv.gz')
    assert len(negative) == 1 and int(negative[0]['error']) < 0
    log = read(raw / 'leaked-reference-verifier.log.gz')
    assert 'Unreleased reference' in log
    rejected = [dict(run=args.run.name, program='leaked-reference', error=negative[0]['error'], reason='Unreleased reference', executed=0)]
    historical = []
    for earlier in args.history:
        found = False
        for mode in ('native','compiled'):
            base = earlier / mode
            if not (base / 'control.rc.gz').exists():
                continue
            found = True
            rc = int(read(base / 'control.rc.gz').strip())
            cr = rows(base / 'cases.csv.gz')
            unobserved_drop = False
            if mode == 'compiled' and rc == 0 and (base / 'lifetimes.csv.gz').exists():
                lr = rows(base / 'lifetimes.csv.gz')
                unobserved_drop = bool(lr) and not any(int(r['old_drop_two']) for r in lr)
            historical.append(dict(run=earlier.name,mode=mode,insmod_rc=read(base/'insmod.rc.gz').strip(),
                controller_rc=rc,trials=len(cr),completed_calls=sum(int(r['final_calls']) for r in cr),
                helper_calls=sum(int(r['final_helper_calls']) for r in cr),
                stale_waiting_calls=sum(int(r['waiting_stale_state']) and r['waiting_a_generation']=='1' for r in cr),
                base_recursion_misses=rows(base/'verdict.csv.gz')[0]['base_recursion_misses'] if mode=='compiled' and (base/'verdict.csv.gz').exists() else '',
                execution_errors=sum(int(r['errors']) for r in cr),
                timeouts=sum(int(r['timeouts']) for r in cr),
                status='missing_drop_observations' if unobserved_drop else 'controller_failure' if rc else 'completed',
                build_error=''))
        if not found:
            assert (earlier/'failure.log.gz').exists()
            historical.append(dict(run=earlier.name,mode='host',insmod_rc='',controller_rc='',trials=0,
                completed_calls=0,helper_calls=0,stale_waiting_calls='',base_recursion_misses='',
                execution_errors='',timeouts='',status='build_failure',build_error='misleading_indentation'))
    for r in attempts:
        r.update(timeouts=0,status='completed_and_extracted',build_error='')
    attempts = historical + attempts
    for name, data in [('cases.csv', cases), ('stages.csv', stages), ('bindings.csv', bindings),
                       ('summary.csv', summaries), ('admission.csv', admissions), ('attempts.csv', attempts), ('lifetimes.csv', lifetimes), ('rejections.csv', rejected)]:
        write(args.out, name, data)
    print('128 case rows, 704 state rows and 704 lifetime rows match; early refs retain old objects; 130 admissions and one unreleased-reference rejection.')

if __name__ == '__main__':
    main()
