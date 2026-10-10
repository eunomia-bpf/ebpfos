#!/usr/bin/env python3
"""Recompute FS-base values and compare every exported field with raw logs."""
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
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, widths=2, slots=6,
        trials=8, supported=1, cr4_enabled=1, mapped=1, guard_present=0, setup_errors=0).items())
    mapped, guard = int(setups[0]['mapped_base']), int(setups[0]['guard_base'])
    assert guard == mapped + 4096 and mapped >> 48 == guard >> 48 == 65535
    inputs = [0, 0x89abcdef, 0x0000000189abcdef, mapped, guard, 0x0100000089abcdef]
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 192
    coverage = set()
    for r in data:
        context, width, slot, trial = (r[k] for k in ('context', 'width', 'slot', 'trial'))
        key = context, width, slot, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        assert r['input'] == inputs[slot] and r['baseline'] == 0x12345000
        assert r['sentinel'] == 0xdecafbad12345678
        fault = bool(width and slot == 5)
        expected = 0x12345000 if fault else inputs[slot] if width else inputs[slot] & 0xffffffff
        assert r['fault'] == fault and r['read64'] == expected and r['read32'] == expected & 0xffffffff
        assert r['saved'] == r['msr_before'] == r['restored'] == r['msr_after']
        assert r['selector_after'] == r['selector']
        assert r['armed'] == r['returned'] and r['armed'] & 512 == 0
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1 and r['task_pc'] == 1
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context) and r['window_irq'] == 1
        if not context: assert r['pc'] == 1
        for k in ('value_errors', 'flag_errors', 'context_errors', 'timeout'): assert r[k] == 0
    assert coverage == set(itertools.product(range(2), range(2), range(6), range(8)))
    totals = dict(cases=192, interrupts=96, fault_cases=sum(r['fault'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_FSBASE_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 578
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
    assert cursor == 194 and states == tails == 192
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), csv_bytes=(here / 'measurements.csv').stat().st_size,
        raw_records=len(matches), maximum_message_characters=max(len(m[0]) for m in matches),
        gzip_files_checked=len(files), task_pc_counts=dict(Counter(r['pc'] for r in data if not r['context'])),
        hard_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        narrow_writes_truncated=sum(not r['width'] and r['input'] > 0xffffffff for r in data),
        wide_reads_differ_from_narrow=sum(r['read64'] != r['read32'] for r in data), groups={})
    for context, width, slot in itertools.product(range(2), range(2), range(6)):
        selected = [r for r in data if (r['context'], r['width'], r['slot']) == (context, width, slot)]
        times = [r['elapsed_ns'] for r in selected]; waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_width{width}_slot{slot}'] = dict(cases=len(selected),
            faults=sum(r['fault'] for r in selected),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
