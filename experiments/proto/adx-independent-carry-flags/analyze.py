#!/usr/bin/env python3
"""Check native ADX records against unbounded arithmetic and paired orders."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def add(a, b, carry, width):
    modulus = 1 << width
    sign = modulus // 2
    total = a + b + carry
    signed_total = (a if a < sign else a - modulus) + (b if b < sign else b - modulus) + carry
    return total % modulus, int(total >= modulus), int(not (-sign <= signed_total < sign))


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 256 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage, by_order = set(), {}
    for r in data:
        context, order, width, mode, trial = (r[k] for k in ('context', 'order', 'width', 'mode', 'trial'))
        key = (context, order, width, mode, trial)
        assert key not in coverage
        coverage.add(key)
        by_order[key] = r
        mask = (1 << width) - 1
        sign = (mask + 1) >> 1
        pairs = [(0, 0), (0, mask), (mask, 0), (mask, 1),
                 (sign - 1, 1), (sign, sign), (mask, mask), (sign, mask)]
        ax, bx = pairs[mode]
        ao, bo = pairs[(mode + 3) % 8]
        seed = [0x40, 0x95, 0x894, 0x8d5][trial]
        cf, of = seed & 1, (seed >> 11) & 1
        assert r['initial_x'] == (ax | (0xdecafbad12340000 & ~mask))
        assert r['initial_o'] == (ao | (0xabcdef0912340000 & ~mask))
        assert r['source_x'] == (bx | (0x123456789abc0000 & ~mask))
        assert r['source_o'] == (bo | (0xfedcba9876540000 & ~mask))
        rx, cx, _ = add(ax, bx, cf, width)
        ro, co, signed_o = add(ao, bo, of, width)
        assert r['cf_in'] == cf and r['of_in'] == of
        assert r['output_x'] == r['expected_x'] == rx
        assert r['output_o'] == r['expected_o'] == ro
        assert r['carry_x'] == cx and r['carry_o'] == co
        assert r['signed_overflow_o'] == signed_o and r['of_signed_disagrees'] == (co != signed_o)
        middle = (seed & ~0x800) | (co << 11) if order else (seed & ~1) | cx
        final = (seed & ~0x801) | cx | (co << 11)
        assert r['armed_arithmetic'] == r['initial_arithmetic'] == seed
        assert r['middle_arithmetic'] == r['expected_middle'] == middle
        assert r['returned_arithmetic'] == r['expected_arithmetic'] == final
        assert r['source_x_after'] == r['source_x'] and r['source_o_after'] == r['source_o']
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        for name in ('value_errors', 'flag_errors', 'source_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, o, w, m, t) for c in range(2) for o in range(2)
                        for w in (32, 64) for m in range(8) for t in range(4)}
    for r in data:
        if r['order']:
            continue
        other = by_order[(r['context'], 1, r['width'], r['mode'], r['trial'])]
        assert all(r[k] == other[k] for k in ('output_x', 'output_o', 'returned_arithmetic',
                                             'source_x_after', 'source_o_after'))
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    totals = dict(cases=256, interrupts=sum(r['context'] for r in data),
                  of_signed_differences=sum(r['of_signed_disagrees'] for r in data),
                  preserved_zf_nonzero=sum(bool(r['returned_arithmetic'] & 0x40) and
                                           bool(r['output_x']) and bool(r['output_o']) for r in data), failures=0)
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    semantic_lines = list(re.finditer(r'PX3_ADX_(SETUP|CASE|RESULT) (.*)', raw))
    assert len(semantic_lines) == len(semantic_rows) == 258
    for match, row in zip(semantic_lines, semantic_rows):
        assert match[1].lower() == row['record']
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=258,
                   independently_checked_instructions=512, matched_order_pairs=128,
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for order in range(2):
            timings = [r['elapsed_ns'] for r in data if r['context'] == context and r['order'] == order]
            summary['timing_ns'][f'context{context}_order{order}'] = dict(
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
