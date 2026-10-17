#!/usr/bin/env python3
"""Keep failed diagnostics separate from the complete notifier matrix."""
import argparse
import csv
import gzip
from pathlib import Path
import re


def fields(line, marker):
    pairs = re.findall(r'(\w+)=(-?\d+)', line.split(marker+' ', 1)[1])
    result = {k: int(v) for k, v in pairs}
    assert len(result) == len(pairs)
    return result


def check_case(r):
    assert len(r) == 48
    kind = r['kind']
    assert kind in (0, 1) and r['hold_ms'] in (3, 20) and 0 <= r['repeat'] < 8
    assert r['index'] == kind*16+(r['hold_ms'] == 20)*8+r['repeat']
    assert r['phase_empty'] == r['observed_empty'] == r['late_returned'] == kind
    assert r['writer_waiting'] == 1-kind
    for k in ('held_active', 'held_entries', 'held_value', 'observed_active', 'observed_value',
              'before_value', 'wake_active', 'final_entries', 'final_completed', 'final_empty', 'callback_stored'):
        assert r[k] == 1, (k, r[k])
    for k in ('held_unregistered', 'observed_unregistered', 'wake_unregistered', 'unregister_rc',
              'late_rc', 'final_rc', 'final_active', 'errors'):
        assert r[k] == 0, (k, r[k])
    assert r['first_rc'] == 1 and r['wake_value'] == 100
    assert r['after_value'] == r['final_value'] == 101
    assert r['first_begin_ns'] <= r['entry_ns'] <= r['unregister_begin_ns'] <= r['phase_begin_ns'] <= r['phase_end_ns'] <= r['late_begin_ns']
    assert r['late_begin_ns'] <= r['observe_begin_ns'] <= r['observe_end_ns'] <= r['staged_ns'] <= r['arm_ns'] < r['wake_ns'] <= r['body_end_ns']
    assert r['body_end_ns'] <= r['unregister_end_ns'] <= r['final_begin_ns'] <= r['final_end_ns']
    assert r['body_end_ns'] <= r['first_end_ns'] <= r['final_begin_ns']
    if kind:
        assert r['late_begin_ns'] <= r['late_end_ns'] <= r['observe_end_ns'] < r['wake_ns']
    else:
        assert r['wake_ns'] <= r['body_end_ns'] <= r['late_end_ns'] <= r['final_begin_ns']
    r['unregister_ns'] = r['unregister_end_ns']-r['unregister_begin_ns']
    r['late_call_ns'] = r['late_end_ns']-r['late_begin_ns']
    r['observe_ns'] = r['observe_end_ns']-r['observe_begin_ns']
    r['phase_wait_ns'] = r['phase_end_ns']-r['phase_begin_ns']
    r['timer_hold_ns'] = r['wake_ns']-r['arm_ns']
    r['unregister_after_body_ns'] = r['unregister_end_ns']-r['body_end_ns']
    r['callback_after_staged_ns'] = r['body_end_ns']-r['staged_ns']
    r['final_call_ns'] = r['final_end_ns']-r['final_begin_ns']


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--build-failure', type=Path, required=True)
    p.add_argument('--failed', type=Path, action='append', required=True)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    log = gzip.decompress((a.build_failure/'build.log.gz').read_bytes()).decode()
    assert 'conflicting types' in log and 'start_thread' in log
    assert not (a.build_failure/'console.log.gz').exists()
    records = [dict(run=str(a.build_failure), record='build-failure', kvm_executed=0,
                    build_name_collision=1, failure_stage='build')]
    case_columns = None
    for directory in a.failed+[a.run]:
        raw = gzip.decompress((directory/'console.log.gz').read_bytes()).decode()
        success = directory == a.run
        assert not any(x in raw for x in ('WARNING:', 'Oops:', 'kernel BUG'))
        if success:
            assert 'PX1_EXIT=0' in raw and 'PX1_FAIL ' not in raw
        else:
            assert 'PX1_EXIT=110' in raw and 'PX1_RESULT ' not in raw
        attempt, seen, cases, failures, diagnostics = 0, [], [], [], []
        for line in raw.splitlines():
            if 'PX1_ROW ' in line:
                r = fields(line, 'PX1_ROW')
                if r['index'] == 0:
                    attempt += 1
                check_case(r)
                if case_columns is None:
                    case_columns = list(r)
                assert list(r) == case_columns
                seen.append((attempt, r['index']))
                cases.append(r)
                records.append(dict(run=str(directory), record='case' if success else 'partial-case',
                                    attempt=attempt, kvm_executed=1, build_name_collision=0, **r))
            elif 'PX1_DIAGNOSTIC ' in line:
                r = fields(line, 'PX1_DIAGNOSTIC')
                stage = re.search(r'\bstage=(\S+)', line)[1]
                assert stage == 'final-joins'
                assert r == dict(index=16, kind=1, error=-110, entries=1, active=0, completed=1,
                                 empty=1, unregister_done=0, first_done=0, late_done=0,
                                 head_offset=440, head_size=448)
                diagnostics.append(r)
                records.append(dict(run=str(directory), record='phase-diagnostic', attempt=attempt,
                                    kvm_executed=1, failure_stage=stage, **{'diag_'+k:v for k,v in r.items()}))
            elif 'PX1_FAIL ' in line:
                r = fields(line, 'PX1_FAIL')
                assert r == dict(index=16, kind=1, error=-110)
                failures.append(r)
                records.append(dict(run=str(directory), record='initializer-failure', attempt=attempt,
                                    kvm_executed=1, index=16, kind=1, error=-110))
            elif 'PX1_RESULT ' in line:
                totals = fields(line, 'PX1_RESULT')
                assert success and 'status=pass' in line
                assert totals == dict(cases=32, entries=32, completed=32, state_increments=64,
                                      late_callbacks=0, final_callbacks=0)
                records.append(dict(run=str(directory), record='module-totals', attempt=attempt,
                                    kvm_executed=1, **{'total_'+k:v for k,v in totals.items()}))
        if success:
            assert seen == [(1, n) for n in range(32)]
            assert len({(r['kind'],r['hold_ms'],r['repeat']) for r in cases}) == 32
            assert not failures and not diagnostics
        else:
            assert seen == [(attempt,n) for attempt in (1,2) for n in range(16)]
            assert len(failures) == 2 and len(diagnostics) in (0,2)
    # Column union preserves every diagnostic without pretending it was a case.
    columns = ['run','record','attempt','kvm_executed','build_name_collision','failure_stage']+case_columns
    for record in records:
        for key in record:
            if key not in columns:
                columns.append(key)
    with a.out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    assert a.out.stat().st_size <= 1_000_000
    print(f'{len(records)} evidence records; 32 complete-matrix cases; {a.out.stat().st_size} bytes')


if __name__ == '__main__':
    main()
