#!/usr/bin/env python3
"""Recompute both operations and carry consumers from full-width arithmetic."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def arithmetic(a, b, width, subtract):
    mask, sign = (1 << width) - 1, 1 << (width - 1)
    wide = a - b if subtract else a + b
    value = wide & mask
    carry = a < b if subtract else wide > mask
    overflow = bool(((a ^ b) if subtract else ~(a ^ b)) & (a ^ value) & sign)
    auxiliary = bool((a ^ b ^ value) & 16)
    flags = int(carry) | ((value & 255).bit_count() % 2 == 0) << 2 | int(auxiliary) << 4
    flags |= (value == 0) << 6 | bool(value & sign) << 7 | int(overflow) << 11
    return value, flags


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    if not (out / 'guest-logs.tar.gz').exists():
        assert [r['record'] for r in rows].count('error') == 1
        assert all(r['record'] in ('build_notice', 'error') for r in rows)
        build = gzip.decompress((out / 'build.log.gz').read_bytes()).decode()
        notices = [line for line in build.splitlines() if 'warning:' in line or 'error:' in line]
        assert [r['notice'] for r in rows if r['record'] == 'build_notice'] == notices
        assert "‘kind’ undeclared" in build
        initial_source = gzip.decompress((out / 'probe.c.gz').read_bytes()).decode()
        assert 'if (kind) UPDATE("sub", suffix' in initial_source
        assert 'if (kind)' not in (here / 'probe.c').read_text()
        gzips = list(out.glob('*.gz'))
        for path in gzips:
            gzip.decompress(path.read_bytes())
        summary = dict(run=out.name, diagnostic_only=True, guest_executed=False,
                       rows=len(rows), build_notices=len(notices), gzip_files_checked=len(gzips),
                       cause='Source edit retained an obsolete macro body; compilation failed before KVM')
        encoded = (json.dumps(summary, indent=2) + '\n').encode()
        (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded))
        print(encoded.decode(), end='')
        return
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 128 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(
        online_cpus=4, forms=2, widths=4, modes=8, trials=2, sahf_supported=1).items())
    extract_notices = [r['notice'] for r in rows if r['record'] == 'extract_notice']
    notice_path = out / 'extract-notice.txt.gz'
    assert extract_notices == ([gzip.decompress(notice_path.read_bytes()).decode().strip()] if notice_path.exists() else [])
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage = set()
    for r in data:
        context, width, mode, trial = (r[k] for k in ('context', 'width', 'mode', 'trial'))
        key = context, width, mode, trial
        assert key not in coverage
        coverage.add(key)
        mask, sign = (1 << width) - 1, 1 << (width - 1)
        low = [0, 1, 15, 16, sign - 1, sign, mask - 1, mask][mode]
        initial = low | (0xdecafbad12340000 & ~mask)
        assert r['initial'] == initial and r['receiver_input'] == 0x1234567800000042
        value, neg_flags = arithmetic(0, low, width, True)
        added_value, add_flags = arithmetic(low ^ mask, 1, width, False)
        assert value == added_value and (neg_flags ^ add_flags) == 17
        expected = value if width == 32 else (initial & ~mask) | value
        assert r['output'] == r['ordinary_output'] == r['expected_output'] == expected
        seed = 0x40 if trial else 0x895
        assert r['initial_arithmetic'] == r['armed_arithmetic'] == r['ordinary_armed'] == seed
        assert r['returned_arithmetic'] == r['expected_arithmetic'] == neg_flags
        assert r['ordinary_arithmetic'] == r['ordinary_expected_arithmetic'] == add_flags
        assert r['flag_difference'] == 17
        assert r['carry'] == neg_flags & 1 and r['ordinary_carry'] == add_flags & 1
        assert r['receiver_output'] == r['expected_receiver'] == r['receiver_input'] + (neg_flags & 1)
        assert r['ordinary_receiver_output'] == r['ordinary_expected_receiver'] == r['receiver_input'] + (add_flags & 1)
        assert abs(r['receiver_output'] - r['ordinary_receiver_output']) == 1
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        for name in ('value_errors', 'flag_errors', 'receiver_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, w, m, t) for c in range(2) for w in (8, 16, 32, 64)
                        for m in range(8) for t in range(2)}
    totals = dict(cases=128, interrupts=sum(r['context'] for r in data),
                  values_equal=sum(r['output'] == r['ordinary_output'] for r in data),
                  cf_differences=sum(bool((r['returned_arithmetic'] ^ r['ordinary_arithmetic']) & 1) for r in data),
                  af_differences=sum(bool((r['returned_arithmetic'] ^ r['ordinary_arithmetic']) & 16) for r in data),
                  receiver_differences=sum(r['receiver_output'] != r['ordinary_receiver_output'] for r in data), failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_NEG_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 130 and len(matches) == 386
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
    assert cursor == 130 and states == tails == 128
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=len(matches),
                   zero_input_cases=sum((r['initial'] & ((1 << r['width']) - 1)) == 0 for r in data),
                   zero_extended_32bit_writes=2 * sum(r['width'] == 32 for r in data),
                   preserved_upper_8_16bit_writes=2 * sum(r['width'] in (8, 16) for r in data),
                   signed_overflow_cases=sum(bool(r['returned_arithmetic'] & 2048) for r in data),
                   gzip_files_checked=len(gzips), extract_notices=extract_notices, notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   maximum_message_characters=max(len(m[0]) for m in matches),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for kind, field in enumerate(('elapsed_ns', 'ordinary_elapsed_ns')):
            timings = [r[field] for r in data if r['context'] == context]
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
