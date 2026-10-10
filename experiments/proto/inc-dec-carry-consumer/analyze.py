#!/usr/bin/env python3
"""Check retained counter updates and their actual ADC consumers independently."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def update(a, width, subtract):
    modulus = 1 << width
    sign = modulus // 2
    total = a - 1 if subtract else a + 1
    result = total % modulus
    signed_a = a if a < sign else a - modulus
    signed_total = signed_a - 1 if subtract else signed_a + 1
    carry = int(total < 0 if subtract else total >= modulus)
    nibble = (a & 15) - 1 if subtract else (a & 15) + 1
    af = int(nibble < 0 if subtract else nibble >= 16)
    of = int(not (-sign <= signed_total < sign))
    pf = int((result & 255).bit_count() % 2 == 0)
    flags = carry | (pf << 2) | (af << 4) | (int(result == 0) << 6)
    flags |= (int(result >= sign) << 7) | (of << 11)
    return result, flags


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
    coverage = set()
    for r in data:
        context, kind, width, mode, trial = (r[k] for k in ('context', 'kind', 'width', 'mode', 'trial'))
        key = (context, kind, width, mode, trial)
        assert key not in coverage
        coverage.add(key)
        mask = (1 << width) - 1
        sign = (mask + 1) >> 1
        a = [0, 1, 15, 16, sign - 1, sign, mask - 1, mask][mode]
        seed = 0x40 if trial else 0x895
        carry = seed & 1
        assert r['initial'] == (a | (0xdecafbad12340000 & ~mask))
        low, ordinary_flags = update(a, width, kind)
        unary_flags = (ordinary_flags & ~1) | carry
        full = low if width == 32 else (r['initial'] & ~mask) | low
        assert r['output'] == r['ordinary_output'] == r['expected_output'] == full
        assert r['returned_arithmetic'] == r['expected_arithmetic'] == unary_flags
        assert r['ordinary_arithmetic'] == r['ordinary_expected_arithmetic'] == ordinary_flags
        assert r['armed_arithmetic'] == r['ordinary_armed'] == r['initial_arithmetic'] == seed
        assert r['carry_in'] == carry and r['ordinary_carry'] == ordinary_flags & 1
        assert r['flag_difference'] == unary_flags ^ ordinary_flags
        receiver = 0x1234567800000042
        assert r['receiver_input'] == receiver
        assert r['receiver_output'] == r['expected_receiver'] == receiver + carry
        assert r['ordinary_receiver_output'] == r['ordinary_expected_receiver'] == receiver + (ordinary_flags & 1)
        assert bool(r['flag_difference']) == (r['receiver_output'] != r['ordinary_receiver_output'])
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        for name in ('value_errors', 'flag_errors', 'receiver_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, k, w, m, t) for c in range(2) for k in range(2)
                        for w in (8, 16, 32, 64) for m in range(8) for t in range(2)}
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    totals = dict(cases=256, interrupts=sum(r['context'] for r in data), values_equal=256,
                  cf_differences=sum(bool(r['flag_difference']) for r in data),
                  receiver_differences=sum(r['receiver_output'] != r['ordinary_receiver_output'] for r in data), failures=0)
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    semantic_lines = list(re.finditer(r'PX3_UNARY_(SETUP|CASE|RESULT) (.*)', raw))
    assert len(semantic_lines) == len(semantic_rows) == 258
    for match, row in zip(semantic_lines, semantic_rows):
        assert match[1].lower() == row['record']
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=258,
                   independently_checked_counter_updates=512, independently_checked_adc_consumers=512,
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for kind in range(2):
            subset = [r for r in data if r['context'] == context and r['kind'] == kind]
            summary['timing_ns'][f'context{context}_kind{kind}'] = {
                name: dict(median=statistics.median(r[name] for r in subset),
                           minimum=min(r[name] for r in subset), maximum=max(r[name] for r in subset))
                for name in ('elapsed_ns', 'ordinary_elapsed_ns')}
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
