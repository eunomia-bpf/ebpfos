#!/usr/bin/env python3
"""Check XGETBV state, recovered vectors and every exported raw field."""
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
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, modes=2, dirty_modes=2,
        slots=4, trials=8, supported=1, enabled=1, setup_errors=0).items())
    indexes = [0, 1, 2, 0xffffffff]
    xcr0, xg1 = int(setups[0]['xcr0']), int(setups[0]['xgetbv1'])
    data = [{k: int(v) if v and re.fullmatch(r'-?\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 256
    coverage = set()
    for r in data:
        mode, dirty, context, slot, trial = (r[k] for k in ('mode', 'dirty', 'context', 'slot', 'trial'))
        key = mode, dirty, context, slot, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        index = indexes[slot]
        cx = index | (0xdecafbad00000000 if dirty else 0)
        assert r['index'] == index and r['cx_input'] == r['cx_after'] == cx
        assert r['ax_sentinel'] == 0xdecafbad12345678 and r['dx_sentinel'] == 0x8765432189abcdef
        assert r['cr4_before'] & (1 << 18)
        expected_cr4 = r['cr4_before'] & ~(1 << 18) if mode else r['cr4_before']
        assert r['cr4_test'] == r['cr4_installed'] == expected_cr4
        assert r['cr4_before'] == r['cr4_restored'] == r['cr4_after']
        assert r['xcr0_after'] == xcr0
        fault = bool(mode or slot >= 2 or (slot == 1 and not xg1))
        assert r['fault'] == fault
        if fault:
            assert r['ax_after'] == (6 if mode else 13) and r['dx_after'] == r['dx_sentinel']
        else:
            assert r['ax_after'] >> 32 == r['dx_after'] >> 32 == 0
            value = (r['dx_after'] << 32) | r['ax_after']
            if not slot: assert value == xcr0
            else: assert value & ~xcr0 == 0  # Optional index 1 is an in-use subset, not an enabled-mask equality.
        assert r['armed'] == r['returned'] and r['armed'] & 512 == 0
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1 and r['task_pc'] == 1
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context) and r['window_irq'] == 1
        if not context: assert r['pc'] == 1
        for k in ('value_errors', 'flag_errors', 'context_errors', 'timeout'): assert r[k] == 0
    assert coverage == set(itertools.product(range(2), range(2), range(2), range(4), range(8)))
    totals = dict(cases=256, interrupts=128, ud_cases=sum(r['fault'] and r['ax_after'] == 6 for r in data),
                  gp_cases=sum(r['fault'] and r['ax_after'] == 13 for r in data),
                  successes=sum(not r['fault'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_XGETBV_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 770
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
    assert cursor == 258 and states == tails == 256
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), csv_bytes=(here / 'measurements.csv').stat().st_size,
        raw_records=len(matches), maximum_message_characters=max(len(m[0]) for m in matches),
        gzip_files_checked=len(files), task_pc_counts=dict(Counter(r['pc'] for r in data if not r['context'])),
        hard_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
        xcr0=xcr0, xgetbv1=xg1, cr4_values=sorted({r['cr4_before'] for r in data}),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        groups={})
    for context, mode in itertools.product(range(2), range(2)):
        selected = [r for r in data if (r['context'], r['mode']) == (context, mode)]
        times = [r['elapsed_ns'] for r in selected]; waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_mode{mode}'] = dict(cases=len(selected),
            faults=sum(r['fault'] for r in selected),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    # RCX parent bits differ, but the XCR index and exception class agree.
    pairs = {(r['mode'], r['context'], r['slot'], r['trial']): r for r in data if not r['dirty']}
    for r in data:
        if r['dirty']:
            other = pairs[r['mode'], r['context'], r['slot'], r['trial']]
            assert r['fault'] == other['fault']
            if r['fault'] or not r['slot']:
                for k in ('ax_after', 'dx_after'): assert r[k] == other[k]
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
