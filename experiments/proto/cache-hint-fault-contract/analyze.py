#!/usr/bin/env python3
"""Audit cache-operation faults, unchanged bytes and full register/flag results."""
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
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, forms=5, sources=4,
        trials=8, clflush_supported=1, mapped=1, same_pfn=1, rw_writable=1, ro_writable=0,
        cr0_wp=1, guard_present=0, page_size=4096, setup_errors=0).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 320
    coverage = set(); source_addresses = {}
    guard = 0xa5a5a5a5a5a5a5a5
    for r in data:
        context, kind, slot, trial = (r[k] for k in ('context', 'kind', 'source_slot', 'trial'))
        key = context, kind, slot, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        expected_fault = kind >= 2 and (slot >= 2 or (kind == 4 and slot == 1))
        expected_pf = expected_fault and slot != 3
        expected_code = (3 if slot == 1 else 2) if kind == 4 else 0
        before = 0xdecafbad12345600 + trial
        expected = (before & ~255) | 0xa5 if kind == 3 and not expected_fault else before
        memory = (guard & 0x00ffffffffffffff) | 0x5a00000000000000 if kind == 4 and not expected_fault else guard
        assert r['before'] == before and r['expected'] == r['output'] == expected
        assert r['source_after'] == r['alias_after'] == memory
        assert r['armed'] == r['returned'] and bool(r['armed'] & 512) != context
        assert r['fault'] == expected_fault and r['fault_entries'] == expected_pf
        if expected_pf:
            assert r['pf_error'] == expected_code and r['fault_address_matches'] == 1
            assert r['fault_ax'] == before and r['fault_cpu'] == 1
            assert r['fault_hard'] == r['hard'] and r['fault_irq'] == 1
        else:
            assert all(r[k] == 0 for k in ('pf_error', 'fault_address_matches', 'fault_ax', 'fault_cpu', 'fault_hard', 'fault_irq'))
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1 and r['task_pc'] == 1
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context)
        if not context: assert r['pc'] == 1
        for k in ('guards', 'value_errors', 'flag_errors', 'fault_errors', 'context_errors', 'timeout'): assert r[k] == 0
        if slot in source_addresses: assert source_addresses[slot] == r['source_address']
        source_addresses[slot] = r['source_address']
    assert coverage == set(itertools.product(range(2), range(5), range(4), range(8)))
    assert source_addresses[0] & 4095 == source_addresses[1] & 4095 == 4095
    assert source_addresses[2] == source_addresses[0] + 1 and source_addresses[3] == 0x0100000000000000
    totals = dict(cases=320, interrupts=160, faults=sum(r['fault'] for r in data),
        page_faults=sum(r['fault_entries'] for r in data), successes=sum(not r['fault'] for r in data), failures=0)
    assert totals['faults'] == 112 and totals['page_faults'] == 64 and totals['successes'] == 208
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_CACHEFAULT_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 962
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
    assert cursor == 322 and states == tails == 320
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), raw_records=len(matches),
        maximum_message_characters=max(len(m[0]) for m in matches), gzip_files_checked=len(files),
        source_addresses=source_addresses, fault_error_counts=dict(Counter(str(r['pf_error']) for r in data if r['fault_entries'])),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))], groups={})
    for context, kind, slot in itertools.product(range(2), range(5), range(4)):
        selected = [r for r in data if (r['context'], r['kind'], r['source_slot']) == (context, kind, slot)]
        times = [r['elapsed_ns'] for r in selected]; waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_kind{kind}_source{slot}'] = dict(cases=len(selected),
            faults=sum(r['fault'] for r in selected), page_faults=sum(r['fault_entries'] for r in selected),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
