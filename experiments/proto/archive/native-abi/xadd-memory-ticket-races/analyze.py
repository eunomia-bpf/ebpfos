#!/usr/bin/env python3
"""Audit every native XADD return against the serialized ticket export."""
import argparse
from collections import Counter
import csv
import gzip
import itertools
import json
from pathlib import Path
import re
import statistics
import struct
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
        assert any('no_llseek' in notice for notice in notices)
        files = list((out.parent / name).glob('*.gz'))
        for path in files: gzip.decompress(path.read_bytes())
        diagnostics[name] = dict(scope='host build only; no KVM', rows=len(earlier),
                                 build_notices=notices, compressed_files=len(files))
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery', 'timeout')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']
    assert len(setups) == 1
    assert all(int(setups[0][key]) == value for key, value in dict(
        online_cpus=4, workers=4, forms=2, widths=2, trials=16, iterations=1024,
        operations_per_trial=4096, aligned=1).items())
    cases = [r for r in rows if r['record'] == 'case']; assert len(cases) == 64
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
        serialized = archive.extractfile('tickets.log').read()
    assert len(serialized) == 64 * 4096 * 8
    dumps = [r for r in rows if r['record'] == 'dump']; assert len(dumps) == 1
    assert int(dumps[0]['bytes']) == len(serialized)
    data = [{key: int(value) if value and re.fullmatch(r'\d+', value) else value
             for key, value in r.items()} for r in cases]
    coverage, ticket_ranges, per_cpu_duplicate_counts = set(), {}, {}
    stream_rows = []
    for r in data:
        mode, width, trial = (r[k] for k in ('mode', 'width', 'trial'))
        key = mode, width, trial
        assert key not in coverage and r['invocation'] == 1
        coverage.add(key)
        index = (mode * 2 + (width == 8)) * 16 + trial
        assert r['case_index'] == index
        values = [value[0] for value in struct.iter_unpack('<Q', serialized[index * 32768:(index + 1) * 32768])]
        assert len(values) == 4096 and all(0 <= value < 4096 for value in values)
        counts = Counter(values)
        assert r['unique'] == len(counts)
        assert r['duplicates'] == sum(count - 1 for count in counts.values())
        assert r['missing'] == 4096 - len(counts) and r['maximum'] == max(values)
        initial = 0 if width == 8 else 0xa5a5a5a500000000
        mask = (1 << (width * 8)) - 1
        assert r['initial'] == initial and r['final'] & ~mask == initial & ~mask
        final_count = r['final'] & mask
        assert 1 <= final_count <= 4096 and r['lost'] == 4096 - final_count
        if mode:
            assert set(values) == set(range(4096)) and final_count == 4096
            assert r['duplicates'] == r['missing'] == r['lost'] == 0
        assert [r[f'cpu{id}'] for id in range(4)] == list(range(4))
        assert [r[f'pc{id}'] for id in range(4)] == [1] * 4 and r['arrived'] == 4
        for key in ('range_errors', 'high_errors', 'context_errors', 'worker_timeouts', 'guard_errors', 'failures'):
            assert r[key] == 0
        ticket_ranges[str(index)] = dict(minimum=min(values), maximum=max(values), unique=len(counts), final_count=final_count)
        # Duplicates within each worker's own sequential return stream reveal
        # repeated counter values even without comparing different workers.
        per_cpu_duplicate_counts[str(index)] = [1024 - len(set(values[id * 1024:(id + 1) * 1024])) for id in range(4)]
        for id in range(4):
            stream = values[id * 1024:(id + 1) * 1024]
            stream_rows.append(dict(run=out.name, case_index=index, mode=mode, width=width, trial=trial, cpu=id,
                count=len(stream), distinct=len(set(stream)), duplicates=len(stream) - len(set(stream)),
                backward_steps=sum(b < a for a, b in zip(stream, stream[1:])), minimum=min(stream),
                maximum=max(stream), final_count=final_count, returns_ge_final=sum(v >= final_count for v in stream),
                elapsed_ns=r[f'elapsed{id}']))
    assert coverage == set(itertools.product(range(2), (4, 8), range(16)))
    totals = dict(cases=64, operations=262144, loss_cases=sum(bool(r['lost']) for r in data),
        duplicate_cases=sum(bool(r['duplicates']) for r in data), lost=sum(r['lost'] for r in data),
        duplicates=sum(r['duplicates'] for r in data), export_bytes=len(serialized), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][key]) == value for key, value in totals.items())
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_XADDMEM_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 66 and len(matches) == 194
    cursor, preceding, states, tails = 0, None, 0, 0
    for match in matches:
        if match[1] in ('STATE', 'TAIL'):
            assert preceding is not None; row = preceding
            states += match[1] == 'STATE'; tails += match[1] == 'TAIL'
        else:
            row = semantic_rows[cursor]; cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE': preceding = row
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]): assert row[key] == value
    assert cursor == 66 and states == tails == 64
    target = here / 'ticket-streams.csv'
    prior = list(csv.DictReader(target.open())) if target.exists() else []
    with target.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(stream_rows[0]), lineterminator='\n'); writer.writeheader()
        writer.writerows([r for r in prior if r['run'] != out.name] + stream_rows)
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), csv_rows=len(all_rows), host_diagnostics=diagnostics, raw_records=len(matches),
        narrow_returns_zero_extended=32 * 4096, narrow_memory_upper32_retained=32,
        tickets_bytes=len(serialized), ticket_ranges=ticket_ranges, stream_rows=len(stream_rows),
        within_worker_duplicates=sum(r['duplicates'] for r in stream_rows),
        within_worker_backward_steps=sum(r['backward_steps'] for r in stream_rows),
        returns_ge_final=sum(r['returns_ge_final'] for r in stream_rows),
        within_worker_duplicate_counts=per_cpu_duplicate_counts,
        maximum_message_characters=max(len(m[0]) for m in matches), gzip_files_checked=len(files),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        grouped_results={}, worker_batch_timing_ns={}, trial_wait_ns={})
    for mode, width in itertools.product(range(2), (4, 8)):
        selected = [r for r in data if r['mode'] == mode and r['width'] == width]
        label = f'mode{mode}_width{width}'
        summary['grouped_results'][label] = dict(cases=len(selected), operations=len(selected) * 4096,
            loss_cases=sum(bool(r['lost']) for r in selected), duplicate_cases=sum(bool(r['duplicates']) for r in selected),
            lost=sum(r['lost'] for r in selected), duplicates=sum(r['duplicates'] for r in selected),
            final_minimum=min(r['final'] & ((1 << (width * 8)) - 1) for r in selected),
            final_maximum=max(r['final'] & ((1 << (width * 8)) - 1) for r in selected),
            minimum_unique=min(r['unique'] for r in selected), maximum_unique=max(r['unique'] for r in selected),
            observed_returns_beyond_final=sum(r['maximum'] >= (r['final'] & ((1 << (width * 8)) - 1)) for r in selected),
            within_worker_duplicates=sum(sum(per_cpu_duplicate_counts[str(r['case_index'])]) for r in selected))
        times = [r[f'elapsed{id}'] for r in selected for id in range(4)]; waits = [r['wait_ns'] for r in selected]
        summary['worker_batch_timing_ns'][label] = dict(median=statistics.median(times), minimum=min(times), maximum=max(times))
        summary['trial_wait_ns'][label] = dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
