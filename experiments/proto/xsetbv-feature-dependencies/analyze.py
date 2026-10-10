#!/usr/bin/env python3
"""Check XSETBV feature dependencies, full register effects and every raw field."""
import argparse
from collections import Counter
import csv
import gzip
import itertools
import json
from pathlib import Path
import re
import statistics
import tarfile


def analyze(out):
    here = Path(__file__).resolve().parent
    rows = [r for r in csv.DictReader((here / 'measurements.csv').open()) if r['run'] == out.name]
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']; assert len(setups) == 1
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, dirty_modes=2,
        slots=7, trials=8, supported=1, enabled=1, setup_errors=0).items())
    xcr0, supported_mask = int(setups[0]['xcr0']), int(setups[0]['supported_mask'])
    assert supported_mask & 7 == 7 and supported_mask & (1 << 63) == 0
    assert xcr0 & ~supported_mask == 0
    if int(setups[0]['xgetbv1']): assert int(setups[0]['index1_read']) & ~xcr0 == 0
    indexes = [0, 0, 0, 0, 0, 0, 1]
    values = [xcr0, 1, 3, 0, 5, xcr0 | (1 << 63), xcr0]
    data = [{k: int(v) if v and re.fullmatch(r'-?\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 224
    coverage = set()
    for r in data:
        dirty, context, slot, trial = (r[k] for k in ('dirty', 'context', 'slot', 'trial'))
        key = dirty, context, slot, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        value = values[slot]
        ax, dx, cx = value & 0xffffffff, value >> 32, indexes[slot]
        if dirty:
            ax |= 0xdecafbad00000000; dx |= 0x8765432100000000; cx |= 0xdeadbeef00000000
        assert r['index'] == indexes[slot] and r['value'] == value
        assert r['ax_input'] == ax and r['dx_input'] == r['dx_after'] == dx
        assert r['cx_input'] == r['cx_after'] == cx
        assert r['cr4_before'] == r['cr4_after'] and r['cr4_before'] & (1 << 18)
        assert r['saved'] == r['restored'] == r['xcr0_after'] == xcr0
        fault = slot >= 3
        assert r['fault'] == fault
        assert r['ax_after'] == (13 if fault else ax)
        assert r['observed'] == (xcr0 if fault else value)
        assert r['armed'] == r['returned'] and r['armed'] & 512 == 0
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1 and r['task_pc'] == 1
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context) and r['window_irq'] == 1
        if not context: assert r['pc'] == 1
        for k in ('value_errors', 'flag_errors', 'context_errors', 'timeout'): assert r[k] == 0
    assert coverage == set(itertools.product(range(2), range(2), range(7), range(8)))
    totals = dict(cases=224, interrupts=112, gp_cases=sum(r['fault'] for r in data),
                  successes=sum(not r['fault'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_XSETBV_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 674
    cursor, preceding, states, tails = 0, None, 0, 0
    for match in matches:
        if match[1] in ('STATE', 'TAIL'):
            assert preceding is not None; row = preceding
            states += match[1] == 'STATE'; tails += match[1] == 'TAIL'
        else:
            row = semantic[cursor]; cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE': preceding = row
        for k, v in re.findall(r'(\w+)=([\w.-]+)', match[2]): assert row[k] == v
    assert cursor == 226 and states == tails == 224
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), csv_bytes=(here / 'measurements.csv').stat().st_size,
        raw_records=len(matches), maximum_message_characters=max(len(m[0]) for m in matches),
        gzip_files_checked=len(files), task_pc_counts=dict(Counter(r['pc'] for r in data if not r['context'])),
        hard_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
        xcr0=xcr0, supported_mask=supported_mask, index1_read=int(setups[0]['index1_read']), cr4_values=sorted({r['cr4_before'] for r in data}),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        groups={})
    for context, slot in itertools.product(range(2), range(7)):
        selected = [r for r in data if (r['context'], r['slot']) == (context, slot)]
        times = [r['elapsed_ns'] for r in selected]; waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_slot{slot}'] = dict(cases=len(selected),
            faults=sum(r['fault'] for r in selected), observed_values=sorted({r['observed'] for r in selected}),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    # Unused upper parent-register bits do not change the write/fault outcome.
    pairs = {(r['context'], r['slot'], r['trial']): r for r in data if not r['dirty']}
    for r in data:
        if r['dirty']:
            other = pairs[r['context'], r['slot'], r['trial']]
            for k in ('fault', 'observed', 'saved', 'restored'): assert r[k] == other[k]
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
