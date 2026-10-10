#!/usr/bin/env python3
"""Recompute MULX old-input products and the final register write priority."""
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
    assert len(cases) == 512 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(
        online_cpus=4, forms=8, widths=2, modes=8, trials=2,
        bmi2_supported=1, sahf_supported=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    destinations = [('l', 'h'), ('l', 'l'), ('d', 'h'), ('l', 'd'),
                    ('s', 'h'), ('l', 's'), ('s', 's'), ('d', 'd')]
    coverage = set()
    written_32 = untouched_32 = 0
    for r in data:
        context, form, width, mode, trial = (r[k] for k in ('context', 'form', 'width', 'mode', 'trial'))
        key = (context, form, width, mode, trial)
        assert key not in coverage
        coverage.add(key)
        modulus = 1 << width
        mask, sign = modulus - 1, modulus // 2
        pairs = [(0, mask), (mask, 1), (mask, mask), (sign, 1), (sign, 2),
                 (sign - 1, 2), (3, 5), (sign - 1, sign - 1)]
        a, b = pairs[mode]
        initial = dict(d=a | (0xdefaced012340000 & ~mask),
                       s=b | (0x123456789abc0000 & ~mask),
                       l=0xdecafbad12345678, h=0xabcdef0987654321)
        assert all(r['initial_' + reg] == value for reg, value in initial.items())
        full = a * b
        low, high = full % modulus, full // modulus
        assert r['expected_low'] == low and r['expected_high'] == high
        low_dest, high_dest = destinations[form]
        # Compute each final register independently; high takes precedence.
        for reg, old in initial.items():
            expected = high if reg == high_dest else low if reg == low_dest else old
            assert r['output_' + reg] == r['expected_' + reg] == expected
            if width == 32:
                if reg in (low_dest, high_dest):
                    assert r['output_' + reg] >> 32 == 0
                    written_32 += 1
                else:
                    assert r['output_' + reg] == old
                    untouched_32 += 1
        seed = 0x40 if trial else 0x895
        assert r['initial_arithmetic'] == r['armed_arithmetic'] == r['returned_arithmetic'] == seed
        assert r['both_destinations_alias'] == int(low_dest == high_dest)
        assert r['distinguishes_high'] == int(low_dest == high_dest and low != high)
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        for name in ('value_errors', 'flag_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, f, w, m, t) for c in range(2) for f in range(8)
                        for w in (32, 64) for m in range(8) for t in range(2)}
    totals = dict(cases=512, interrupts=sum(r['context'] for r in data),
                  same_destination_cases=sum(r['both_destinations_alias'] for r in data),
                  distinguishing_high_cases=sum(r['distinguishes_high'] for r in data), failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    semantic_lines = list(re.finditer(r'PX3_MULX_(SETUP|CASE|RESULT) (.*)', raw))
    assert len(semantic_lines) == len(semantic_rows) == 514
    for match, row in zip(semantic_lines, semantic_rows):
        assert match[1].lower() == row['record']
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=514,
                   input_alias_cases=sum(r['form'] >= 2 for r in data),
                   zero_extended_32bit_writes=written_32, unchanged_32bit_other_registers=untouched_32,
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for width in (32, 64):
            timings = [r['elapsed_ns'] for r in data if r['context'] == context and r['width'] == width]
            summary['timing_ns'][f'context{context}_width{width}'] = dict(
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
