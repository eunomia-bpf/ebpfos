#!/usr/bin/env python3
"""Recompute loaded bytes and fault continuations from full-register observations."""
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
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 288 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(online_cpus=4, forms=3, patterns=4,
        flag_states=2, source_slots=3, movbe_supported=1, mapped=1, guard_present=0,
        page_size=4096, setup_errors=0).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    originals = [0, 0xdecafbad12345678, 0x0123456789abcdef, 0x12212112]
    source_bytes = bytes.fromhex('efcdab8967452301')
    coordinates = ('context', 'width', 'source_slot', 'pattern', 'flag_slot', 'kind')
    indexed = {}
    for r in data:
        key = tuple(r[k] for k in coordinates)
        assert key not in indexed and r['invocation'] == 1
        indexed[key] = r
        width, source_slot, pattern, kind = (r[k] for k in ('width', 'source_slot', 'pattern', 'kind'))
        original = originals[pattern]
        fault = source_slot != 0
        if not fault:
            expected = int.from_bytes(source_bytes[-width:], 'big')
        elif kind == 1:
            expected = int.from_bytes(original.to_bytes(8, 'little')[:width], 'big')
        else:
            expected = original
        assert r['before'] == original and r['expected'] == r['output'] == expected
        assert r['source_value'] == r['source_after'] == int.from_bytes(source_bytes, 'little')
        offset = 4096 - (width if source_slot == 0 else 0 if source_slot == 1 else width // 2)
        assert r['source_offset'] == offset and r['guards'] == 0
        assert r['fault'] == r['fault_entries'] == int(fault)
        assert r['pf_error'] == 0 and r['fault_address_matches'] == int(fault)
        assert r['fault_cpu'] == int(fault) and r['fault_hard'] == (r['hard'] if fault else 0)
        assert r['fault_irq'] == int(fault)
        assert r['initial_arithmetic'] == (0x8d5 if r['flag_slot'] else 0)
        assert r['armed'] & 0x8d5 == r['initial_arithmetic']
        assert r['armed'] == r['returned'] and bool(r['armed'] & 512) == (not r['context'])
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(r['context']) and r['irq_disabled'] == r['context']
        assert (r['context'] and r['pc'] >= 65536) or (not r['context'] and r['pc'] == 1)
        for name in ('value_errors', 'flag_errors', 'fault_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert set(indexed) == set(itertools.product(range(2), (4, 8), range(3), range(4), range(2), range(3)))
    comparisons = []
    for coord in itertools.product(range(2), (4, 8), range(3), range(4), range(2)):
        native, unsafe, guarded = [indexed[coord + (kind,)] for kind in range(3)]
        assert native['output'] == guarded['output']
        assert native['fault'] == unsafe['fault'] == guarded['fault']
        assert native['armed'] == unsafe['armed'] == guarded['armed']
        if not native['fault']:
            assert native['output'] == unsafe['output']
        comparisons.append((native, unsafe, guarded))
    totals = dict(cases=288, interrupts=sum(r['context'] for r in data),
        faults=sum(r['fault'] for r in data), successes=sum(not r['fault'] for r in data),
        unsafe_differences=sum(a['output'] != b['output'] for a, b, c in comparisons), failures=0)
    assert totals == dict(cases=288, interrupts=144, faults=192, successes=96, unsafe_differences=40, failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_MOVBE_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 290 and len(matches) == 866
    cursor, preceding_case, states, tails = 0, None, 0, 0
    for match in matches:
        if match[1] in ('STATE', 'TAIL'):
            assert preceding_case is not None
            row = preceding_case
            states += match[1] == 'STATE'
            tails += match[1] == 'TAIL'
        else:
            row = semantic_rows[cursor]
            cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE':
                preceding_case = row
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    assert cursor == 290 and states == tails == 288
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=len(matches), comparisons=len(comparisons),
        unsafe_differences_by_width=dict(Counter(a['width'] for a, b, c in comparisons if a['output'] != b['output'])),
        native_or_guarded_faults_preserving_register=sum(r['fault'] and r['kind'] != 1 and r['output'] == r['before'] for r in data),
        unsafe_faults_clearing_nonzero_upper32=sum(r['fault'] and r['kind'] == 1 and r['width'] == 4 and r['before'] >> 32 != 0 and r['output'] >> 32 == 0 for r in data),
        mapped_narrow_zero_extensions=sum(not r['fault'] and r['width'] == 4 and r['output'] >> 32 == 0 for r in data),
        fault_address_counts=dict(Counter(r['source_slot'] for r in data if r['fault'])),
        gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
        maximum_message_characters=max(len(m[0]) for m in matches), timing_ns={}, wait_ns={},
        guest_warnings=[line for line in raw.splitlines() if any(token in line for token in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))])
    for context, fault, kind in itertools.product(range(2), range(2), range(3)):
        times = [r['elapsed_ns'] for r in data if r['context'] == context and r['fault'] == fault and r['kind'] == kind]
        summary['timing_ns'][f'context{context}_fault{fault}_kind{kind}'] = dict(
            median=statistics.median(times), minimum=min(times), maximum=max(times))
    waits = [r['wait_ns'] for r in data if r['context']]
    summary['wait_ns'] = dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded))
    print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
