#!/usr/bin/env python3
"""Check full products using unbounded signed and unsigned multiplication."""
import argparse
from collections import Counter
import csv
import gzip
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
    assert len(cases) == 320 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage, by_kind = set(), {}
    for r in data:
        context, kind, width, mode, trial = (r[k] for k in ('context', 'kind', 'width', 'mode', 'trial'))
        key = (context, kind, width, mode, trial)
        assert key not in coverage
        coverage.add(key)
        by_kind[key] = r
        modulus = 1 << width
        mask, sign = modulus - 1, modulus // 2
        pairs = [(0, mask), (mask, 1), (mask, mask), (sign, 1), (sign, 2),
                 (sign - 1, 2), (3, 5), (sign - 1, sign - 1), (1, mask), (mask, 2)]
        a, b = pairs[mode]
        seed = 0x40 if trial else 0x895
        assert r['initial_a'] == (a | (0xdecafbad12345600 & ~mask))
        assert r['initial_d'] == 0xabcdef0987654321
        assert r['source_input'] == (b | (0x123456789abc0000 & ~mask))
        sa, sb = (a if a < sign else a - modulus), (b if b < sign else b - modulus)
        full = sa * sb if kind else a * b
        low = full % modulus
        high = (full % (modulus * modulus)) // modulus
        overflow = int(not (-sign <= full < sign)) if kind else int(full >= modulus)
        if width == 8:
            expected_a = (r['initial_a'] & ~65535) | (full % 65536)
            expected_d = r['initial_d']
        elif width == 16:
            expected_a = (r['initial_a'] & ~mask) | low
            expected_d = (r['initial_d'] & ~mask) | high
        else:
            expected_a, expected_d = low, high
        assert r['output_a'] == r['expected_a'] == expected_a
        assert r['output_d'] == r['expected_d'] == expected_d
        assert r['low_product'] == r['expected_low'] == low
        assert r['high_product'] == r['expected_high'] == high
        assert r['flag_mask'] == 0x801
        assert r['expected_arithmetic'] == (0x801 if overflow else 0)
        assert r['returned_arithmetic'] & 0x801 == r['expected_arithmetic']
        assert r['expected_overflow'] == overflow
        assert r['armed_arithmetic'] == r['initial_arithmetic'] == seed
        assert r['source_output'] == r['source_input']
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        for name in ('value_errors', 'flag_errors', 'source_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, k, w, m, t) for c in range(2) for k in range(2)
                        for w in (8, 16, 32, 64) for m in range(10) for t in range(2)}
    high_differences = overflow_differences = 0
    for r in data:
        if r['kind']:
            continue
        signed = by_kind[(r['context'], 1, r['width'], r['mode'], r['trial'])]
        assert r['low_product'] == signed['low_product']
        high_differences += r['high_product'] != signed['high_product']
        overflow_differences += r['expected_overflow'] != signed['expected_overflow']
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    totals = dict(cases=320, interrupts=sum(r['context'] for r in data),
                  signed_high_nonzero_fits=sum(bool(r['kind'] and r['high_product'] and
                                                  not r['expected_overflow']) for r in data),
                  signed_high_zero_overflows=sum(bool(r['kind'] and not r['high_product'] and
                                                     r['expected_overflow']) for r in data), failures=0)
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    semantic_lines = list(re.finditer(r'PX3_PRODUCT_(SETUP|CASE|RESULT) (.*)', raw))
    assert len(semantic_lines) == len(semantic_rows) == 322
    for match, row in zip(semantic_lines, semantic_rows):
        assert match[1].lower() == row['record']
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=322,
                   matched_low_product_pairs=160, high_product_differences=high_differences,
                   overflow_differences=overflow_differences,
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for kind in range(2):
            timings = [r['elapsed_ns'] for r in data if r['context'] == context and r['kind'] == kind]
            summary['timing_ns'][f'context{context}_kind{kind}'] = dict(
                median=statistics.median(timings), minimum=min(timings), maximum=max(timings))
    waits = [r['wait_ns'] for r in data if r['context']]
    summary['wait_ns'] = dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits))
    summary['guest_warnings'] = [line for line in raw.splitlines() if any(
        token in line for token in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))]
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded))
    print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
