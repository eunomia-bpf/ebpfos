#!/usr/bin/env python3
"""Compare four-worker results with every possible serial exchange order."""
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
    all_rows = list(csv.DictReader((here / 'measurements.csv').open()))
    rows = [r for r in all_rows if r['run'] == out.name]
    diagnostics = {}
    for name in sorted({r['run'] for r in all_rows if r['record'] == 'error'}):
        earlier = [r for r in all_rows if r['run'] == name]
        notices = [r['notice'] for r in earlier if r['record'] == 'build_notice']
        assert not any(r['record'] in ('case', 'cpu', 'exit') for r in earlier)
        assert any('get_current' in notice for notice in notices)
        raw_path = out.parent / name
        compressed = list(raw_path.glob('*.gz'))
        for path in compressed: gzip.decompress(path.read_bytes())
        diagnostics[name] = dict(scope='host build only; no KVM', rows=len(earlier),
                                 build_notices=notices, compressed_files=len(compressed))
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery', 'timeout')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']
    assert len(setups) == 1
    assert all(int(setups[0][key]) == value for key, value in dict(
        online_cpus=4, workers=4, forms=3, widths=2, trials=128, aligned=1).items())
    cases = [r for r in rows if r['record'] == 'case']
    assert len(cases) == 768
    data = [{key: int(value) if value and re.fullmatch(r'\d+', value) else value
             for key, value in r.items()} for r in cases]
    coverage, orders, narrow_returns = set(), Counter(), 0
    token = 0xdecafbad00000000
    for r in data:
        mode, width, trial = (r[k] for k in ('mode', 'width', 'trial'))
        key = mode, width, trial
        assert key not in coverage and r['invocation'] == 1
        coverage.add(key)
        mask = (1 << (width * 8)) - 1
        initial = 0 if width == 8 else 0xa5a5a5a500000000
        incoming = [token + id + 1 for id in range(4)]
        old = [r[f'old{id}'] for id in range(4)]
        assert [r[f'incoming{id}'] for id in range(4)] == incoming
        assert r['initial'] == initial and r['final'] & ~mask == initial & ~mask
        assert r['final'] & mask in {value & mask for value in incoming}
        # Independently enumerate all 24 legal serial orders instead of
        # reusing the native chain reconstruction or its emitted verdict.
        legal = []
        for order in itertools.permutations(range(4)):
            state, returns = initial & mask, [None] * 4
            for id in order:
                returns[id] = state
                state = incoming[id] & mask
            if old == returns and r['final'] == (initial & ~mask) | state:
                legal.append(order)
        assert bool(legal) == (mode < 2) == bool(r['serializable'])
        if mode < 2:
            assert len(legal) == 1 and r['chain_steps'] == 4
            encoded = sum((id + 1) << (4 * i) for i, id in enumerate(legal[0]))
            assert r['order'] == encoded and r['distinct_reads'] == 4 and r['zero_reads'] == 1
            orders[(mode, width, encoded)] += 1
        else:
            assert old == [0] * 4 and r['chain_steps'] == 1 and r['order'] == 1
            assert r['distinct_reads'] == 1 and r['zero_reads'] == 4
        assert [r[f'cpu{id}'] for id in range(4)] == list(range(4))
        assert [r[f'pc{id}'] for id in range(4)] == [1] * 4
        assert r['arrived'] == 4 and r['loaded'] == (4 if mode == 2 else 0)
        for key in ('context_errors', 'worker_timeouts', 'guard_errors', 'failures'):
            assert r[key] == 0
        if width == 4:
            assert all(value >> 32 == 0 for value in old)
            narrow_returns += 4
    assert coverage == set(itertools.product(range(3), (4, 8), range(128)))
    results = [r for r in rows if r['record'] == 'result']
    totals = dict(cases=768, atomic_cases=512, split_cases=256, operations=3072,
                  zero_returns=sum(r['zero_reads'] for r in data), failures=0)
    assert totals['zero_returns'] == 1536 and len(results) == 1
    assert all(int(results[0][key]) == value for key, value in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_XCHGMEM_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 770 and len(matches) == 2306
    cursor, preceding, states, tails = 0, None, 0, 0
    for match in matches:
        if match[1] in ('STATE', 'TAIL'):
            assert preceding is not None
            row = preceding
            states += match[1] == 'STATE'; tails += match[1] == 'TAIL'
        else:
            row = semantic_rows[cursor]; cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE': preceding = row
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]): assert row[key] == value
    assert cursor == 770 and states == tails == 768
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), csv_rows=len(all_rows), host_diagnostics=diagnostics, raw_records=len(matches),
        narrow_returns_zero_extended=narrow_returns,
        narrow_memory_upper32_retained=sum(r['width'] == 4 and r['final'] >> 32 == 0xa5a5a5a5 for r in data),
        serial_order_counts={f'mode{mode}_width{width}': dict((str(order), n) for (m, w, order), n in orders.items() if m == mode and w == width)
                             for mode, width in itertools.product(range(2), (4, 8))},
        split_final_writer_counts=dict(Counter(str(r['final'] & 7) for r in data if r['mode'] == 2)),
        maximum_message_characters=max(len(m[0]) for m in matches), gzip_files_checked=len(files),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        operation_timing_ns={}, trial_wait_ns={})
    for mode, width in itertools.product(range(3), (4, 8)):
        selected = [r for r in data if r['mode'] == mode and r['width'] == width]
        times = [r[f'elapsed{id}'] for r in selected for id in range(4)]
        waits = [r['wait_ns'] for r in selected]
        summary['operation_timing_ns'][f'mode{mode}_width{width}'] = dict(
            median=statistics.median(times), minimum=min(times), maximum=max(times))
        summary['trial_wait_ns'][f'mode{mode}_width{width}'] = dict(
            median=statistics.median(waits), minimum=min(waits), maximum=max(waits))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
