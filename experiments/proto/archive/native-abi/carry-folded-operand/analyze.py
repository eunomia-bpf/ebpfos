#!/usr/bin/env python3
"""Independently check the retained native cases using unbounded integers."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def arithmetic(a, b, carry, width, subtract):
    modulus = 1 << width
    sign = modulus >> 1
    full = a - b - carry if subtract else a + b + carry
    result = full % modulus
    signed_a = a if a < sign else a - modulus
    signed_b = b if b < sign else b - modulus
    signed_full = signed_a - signed_b - carry if subtract else signed_a + signed_b + carry
    cf = full < 0 if subtract else full >= modulus
    nibble = (a & 15) - (b & 15) - carry if subtract else (a & 15) + (b & 15) + carry
    af = nibble < 0 if subtract else nibble >= 16
    of = signed_full < -sign or signed_full >= sign
    pf = (result & 255).bit_count() % 2 == 0
    flags = int(cf) | (int(pf) << 2) | (int(af) << 4) | (int(result == 0) << 6)
    flags |= (int(result >= sign) << 7) | (int(of) << 11)
    return result, flags


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 320 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    data = [dict(r) for r in cases]
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in data]
    coverage = set()
    for r in data:
        context, kind, width, mode, trial = (r[k] for k in ('context', 'kind', 'width', 'mode', 'trial'))
        key = (context, kind, width, mode, trial)
        assert key not in coverage
        coverage.add(key)
        mask = (1 << width) - 1
        sign = (mask + 1) >> 1
        pairs = [(0, mask), (mask, mask), (sign, mask), (0, sign - 1),
                 (sign - 1, sign - 1), (sign, sign - 1), (0, 15), (15, 15), (mask, 0), (sign, 0)]
        a, b = pairs[mode]
        seed = 0x40 if trial else 0x895
        carry = seed & 1
        folded_b = (b + carry) & mask
        assert r['initial'] == (a | (0xdecafbad12340000 & ~mask))
        assert r['source_input'] == (b | (0x123456789abc0000 & ~mask))
        assert r['folded_input'] == (folded_b | (r['source_input'] & ~mask))
        actual, flags = arithmetic(a, b, carry, width, kind)
        folded, folded_flags = arithmetic(a, folded_b, 0, width, kind)
        assert actual == folded
        full = actual if width == 32 else (r['initial'] & ~mask) | actual
        assert r['output'] == r['folded_output'] == r['expected_output'] == full
        assert r['expected_low'] == actual
        assert r['returned_arithmetic'] == r['expected_arithmetic'] == flags
        assert r['folded_arithmetic'] == r['folded_expected_arithmetic'] == folded_flags
        assert r['initial_arithmetic'] == r['armed_arithmetic'] == r['folded_armed'] == seed
        assert r['carry_in'] == carry
        assert r['flag_difference'] == flags ^ folded_flags
        assert r['source_output'] == r['source_input'] and r['folded_source_output'] == r['folded_input']
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        for name in ('value_errors', 'flag_errors', 'source_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, k, w, m, t) for c in range(2) for k in range(2)
                        for w in (8, 16, 32, 64) for m in range(10) for t in range(2)}
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    totals = dict(cases=len(data), interrupts=sum(r['context'] for r in data), values_equal=320,
                  flags_different=sum(bool(r['flag_difference']) for r in data),
                  cf_different=sum(bool(r['flag_difference'] & 1) for r in data),
                  af_different=sum(bool(r['flag_difference'] & 16) for r in data),
                  of_different=sum(bool(r['flag_difference'] & 0x800) for r in data),
                  folded_wraps=sum((r['folded_input'] & ((1 << r['width']) - 1)) <
                                   (r['source_input'] & ((1 << r['width']) - 1)) for r in data), failures=0)
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    semantic_lines = list(re.finditer(r'PX3_CARRY_(SETUP|CASE|RESULT) (.*)', raw))
    assert len(semantic_lines) == len(semantic_rows) == 322
    for match, row in zip(semantic_lines, semantic_rows):
        assert match[1].lower() == row['record']
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=322,
                   independently_checked_instructions=640, gzip_files_checked=len(gzips),
                   notices=[r for r in rows if r['record'] == 'notice'],
                   flag_difference_counts=dict(Counter(r['flag_difference'] for r in data)),
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for kind in range(2):
            subset = [r for r in data if r['context'] == context and r['kind'] == kind]
            summary['timing_ns'][f'context{context}_kind{kind}'] = {
                name: dict(median=statistics.median(r[name] for r in subset),
                           minimum=min(r[name] for r in subset), maximum=max(r[name] for r in subset))
                for name in ('elapsed_ns', 'folded_elapsed_ns')}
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
