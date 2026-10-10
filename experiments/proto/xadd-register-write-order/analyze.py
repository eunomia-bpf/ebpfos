#!/usr/bin/env python3
"""Audit original operand snapshots and opposing register-write orders."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def addition_flags(a, b, width):
    modulus, sign = 1 << width, 1 << (width - 1)
    total = a + b
    value = total % modulus
    signed_a = a - modulus if a & sign else a
    signed_b = b - modulus if b & sign else b
    overflow = not (-sign <= signed_a + signed_b < sign)
    return (int(total >= modulus) | ((value & 255).bit_count() % 2 == 0) << 2 |
            int((a & 15) + (b & 15) >= 16) << 4 | (value == 0) << 6 |
            bool(value & sign) << 7 | int(overflow) << 11)


def write_field(registers, field, value, width):
    name, offset = field
    mask = ((1 << width) - 1) << offset
    low = value % (1 << width)
    registers[name] = low if width == 32 else (registers[name] & ~mask) | (low << offset)


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 400 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(
        online_cpus=4, forms=4, widths=4, modes=10, trials=2, controls=2, sahf_supported=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage = set()
    zero_extended_writes, retained32, byte_pairs = 0, 0, 0
    for r in data:
        context, width, form, mode, trial = (r[k] for k in ('context', 'width', 'form', 'mode', 'trial'))
        key = context, width, form, mode, trial
        assert key not in coverage and r['invocation'] == 1
        coverage.add(key)
        mask, sign = (1 << width) - 1, 1 << (width - 1)
        d, s = [(0, 0), (0, 1), (1, 0), (15, 1), (sign - 1, 1),
                (sign, sign), (mask, 1), (mask, mask), (0x55, 0xaa), (0xaa, 0x55)][mode]
        initial = dict(d=d | (0xdecafbad12340000 & ~mask), s=s | (0x1122334455660000 & ~mask))
        if form >= 2:
            assert width == 8
            initial['d'] = 0xdecafbad12340000 | (s << 8) | d
        assert r['input_d'] == initial['d'] and r['input_s'] == initial['s']
        destination = ('d', 8 if form == 3 else 0)
        source = ('s', 0) if form == 0 else ('d', 8 if form == 2 else 0)
        old_d = (initial[destination[0]] >> destination[1]) & mask
        old_s = (initial[source[0]] >> source[1]) & mask
        total = (old_d + old_s) % (1 << width)
        assert r['old_destination'] == old_d and r['old_source'] == old_s and r['sum'] == total
        # XADD gives the sum write priority. The executed expansion reverses it.
        native, expanded = initial.copy(), initial.copy()
        write_field(native, source, old_d, width)
        write_field(native, destination, total, width)
        write_field(expanded, destination, total, width)
        write_field(expanded, source, old_d, width)
        assert r['d0'] == r['expected_d'] == native['d']
        assert r['d1'] == r['expanded_expected_d'] == expanded['d']
        assert r['s0'] == r['s1'] == r['expected_s'] == native['s'] == expanded['s']
        assert r['value_difference'] == int(native != expanded)
        if form != 1:
            assert native == expanded
        flags = addition_flags(old_d, old_s, width)
        assert r['returned0'] == r['returned1'] == r['expected_flags'] == flags
        seed = 0x40 if trial else 0x895
        assert r['initial_arithmetic'] == r['armed0'] == r['armed1'] == seed
        for kind in range(2):
            if width == 32:
                assert r[f'd{kind}'] >> 32 == 0
                zero_extended_writes += 1
                if form == 0:
                    assert r[f's{kind}'] >> 32 == 0
                    zero_extended_writes += 1
                else:
                    assert r[f's{kind}'] == initial['s'] and r[f's{kind}'] >> 32 != 0
                    retained32 += 1
            if form >= 2:
                assert r[f'd{kind}'] & ~65535 == initial['d'] & ~65535
                assert r[f's{kind}'] == initial['s']
                byte_pairs += 1
            elif width in (8, 16):
                assert r[f'd{kind}'] & ~mask == initial['d'] & ~mask
                assert r[f's{kind}'] & ~mask == initial['s'] & ~mask
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        for name in ('value_errors', 'flag_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, w, f, m, t) for c in range(2) for w in (8, 16, 32, 64)
                        for f in range(4) if w == 8 or f < 2 for m in range(10) for t in range(2)}
    totals = dict(cases=400, interrupts=sum(r['context'] for r in data),
                  value_differences=sum(r['value_difference'] for r in data),
                  same_register_sum_wins=sum(r['form'] == 1 and (r['d0'] & ((1 << r['width']) - 1)) != r['old_destination'] for r in data), failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_XADD_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 402 and len(matches) == 1202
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
    assert cursor == 402 and states == tails == 400
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=len(matches),
                   zero_extended_32bit_writes=zero_extended_writes, retained_32bit_source_observations=retained32,
                   high_low_byte_pair_sequences=byte_pairs,
                   same_register_cases=sum(r['form'] == 1 for r in data),
                   independent_register_cases=sum(r['form'] == 0 for r in data),
                   zf_set_with_nonzero_expanded_destination=sum(bool(r['returned1'] & 64) and bool((r['d1'] >> (8 if r['form'] == 3 else 0)) & ((1 << r['width']) - 1)) for r in data),
                   signed_overflow_cases=sum(bool(r['returned0'] & 2048) for r in data),
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   maximum_message_characters=max(len(m[0]) for m in matches),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for form in range(4):
            for kind in range(2):
                timings = [r[f'elapsed{kind}'] for r in data if r['context'] == context and r['form'] == form]
                summary['timing_ns'][f'context{context}_form{form}_kind{kind}'] = dict(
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
