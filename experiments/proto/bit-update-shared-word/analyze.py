#!/usr/bin/env python3
"""Independently compare complete carry/memory observations with 24 orders."""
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
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery', 'timeout')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']; assert len(setups) == 1
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, workers=4,
        forms=2, opcodes=3, domains=2, width=8, trials=128, aligned=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 1536
    coverage = set()
    for r in data:
        mode, opcode, domain, trial = (r[k] for k in ('mode', 'opcode', 'domain', 'trial'))
        key = mode, opcode, domain, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        touched = 15 if domain else 1
        initial = 0xa5a5a5a500000000 | (touched if opcode == 1 else 0)
        bits = [id if domain else 0 for id in range(4)]
        carries = [r[f'cf{id}'] for id in range(4)]
        assert r['initial'] == initial and [r[f'bit{id}'] for id in range(4)] == bits
        assert all(cf in (0, 1) for cf in carries)
        assert r['final'] & ~touched == initial & ~touched
        orders = 0; expected = None
        for order in itertools.permutations(range(4)):
            state, returns = initial, [None] * 4
            for id in order:
                bitmask = 1 << bits[id]; returns[id] = bool(state & bitmask)
                if opcode == 0: state |= bitmask
                elif opcode == 1: state &= ~bitmask
                else: state ^= bitmask
            if expected is not None: assert state == expected
            expected = state
            orders += returns == carries and state == r['final']
        assert r['serial_orders'] == orders and r['expected_final'] == expected
        assert r['memory_match'] == (r['final'] == expected)
        assert r['carry_hidden'] == (r['final'] == expected and not orders)
        if mode: assert orders > 0
        assert [r[f'cpu{id}'] for id in range(4)] == list(range(4))
        assert [r[f'pc{id}'] for id in range(4)] == [1] * 4 and r['arrived'] == 4
        for k in ('context_errors', 'worker_timeouts', 'guard_errors', 'failures'): assert r[k] == 0
    assert coverage == set(itertools.product(range(2), range(3), range(2), range(128)))
    totals = dict(cases=1536, operations=6144, nonserial_cases=sum(not r['serial_orders'] for r in data),
        memory_mismatches=sum(not r['memory_match'] for r in data), hidden_cases=sum(r['carry_hidden'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_BITMEM_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 4610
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
    assert cursor == 1538 and states == tails == 1536
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), raw_records=len(matches),
        maximum_message_characters=max(len(m[0]) for m in matches), gzip_files_checked=len(files),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        groups={})
    for mode, opcode, domain in itertools.product(range(2), range(3), range(2)):
        selected = [r for r in data if (r['mode'], r['opcode'], r['domain']) == (mode, opcode, domain)]
        times = [r[f'elapsed{id}'] for r in selected for id in range(4)]
        waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'mode{mode}_opcode{opcode}_domain{domain}'] = dict(
            cases=len(selected), nonserial=sum(not r['serial_orders'] for r in selected),
            memory_mismatches=sum(not r['memory_match'] for r in selected), hidden=sum(r['carry_hidden'] for r in selected),
            final_low4_counts=dict(Counter(str(r['final'] & 15) for r in selected)),
            carry_ones_counts=dict(Counter(str(sum(r[f'cf{id}'] for id in range(4))) for r in selected)),
            serial_order_counts=dict(Counter(str(r['serial_orders']) for r in selected)),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
