#!/usr/bin/env python3
"""Audit page-table samples without treating uninvalidated zero bits as no use."""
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
        assert any('pteval_t' in notice and 'format' in notice for notice in notices)
        files = list((out.parent / name).glob('*.gz'))
        for path in files: gzip.decompress(path.read_bytes())
        diagnostics[name] = dict(scope='host build only; no KVM', rows=len(earlier),
                                 build_notices=notices, compressed_files=len(files))
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']; assert len(setups) == 1
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, forms=6, invalidation_modes=2,
        trials=16, clflush_supported=1, mapped=1, page_size=4096, ad_mask=96, setup_errors=0).items())
    original = int(setups[0]['original_pte']); base = original & ~96
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 384
    coverage = set(); guard = 0xa5a5a5a5a5a5a5a5; before = 0xdecafbad12345678
    for r in data:
        context, mode, kind, trial = (r[k] for k in ('context', 'mode', 'kind', 'trial'))
        key = context, mode, kind, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        assert r['warm_pte'] == base | 96 and r['cleared_pte'] == base
        assert r['after_pte'] & ~96 == base
        assert r['warm_a'] == r['warm_d'] == 1
        assert r['after_a'] == bool(r['after_pte'] & 32) and r['after_d'] == bool(r['after_pte'] & 64)
        if mode and kind == 1: assert r['after_a'] == 1 and r['after_d'] == 0
        if mode and kind == 2: assert r['after_a'] == r['after_d'] == 1
        expected = (before & ~255) | 0xa5 if kind == 1 else before
        assert r['output'] == expected and r['word_after'] == guard
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1 and r['task_pc'] == 1
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context) and r['window_irq'] == 1
        if not context: assert r['pc'] == 1
        for k in ('guards', 'value_errors', 'pte_errors', 'context_errors', 'timeout'): assert r[k] == 0
    assert coverage == set(itertools.product(range(2), range(2), range(6), range(16)))
    totals = dict(cases=384, interrupts=192, accessed_cases=sum(r['after_a'] for r in data),
        dirty_cases=sum(r['after_d'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_PTEAD_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 1154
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
    assert cursor == 386 and states == tails == 384
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), all_csv_rows=len(all_rows),
        host_diagnostics=diagnostics, raw_records=len(matches),
        maximum_message_characters=max(len(m[0]) for m in matches), gzip_files_checked=len(files),
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))], groups={})
    for context, mode, kind in itertools.product(range(2), range(2), range(6)):
        selected = [r for r in data if (r['context'], r['mode'], r['kind']) == (context, mode, kind)]
        times = [r['elapsed_ns'] for r in selected]; waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_mode{mode}_kind{kind}'] = dict(cases=len(selected),
            accessed=sum(r['after_a'] for r in selected), dirty=sum(r['after_d'] for r in selected),
            ad_counts=dict(Counter(f"{r['after_a']}{r['after_d']}" for r in selected)),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
