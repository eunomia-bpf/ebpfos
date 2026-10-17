#!/usr/bin/env python3
"""Audit measured registers and retain the rejected unconditional-write hypothesis."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def compare_flags(a, b, width):
    modulus, sign = 1 << width, 1 << (width - 1)
    value = (a - b) % modulus
    signed_a = a - modulus if a & sign else a
    signed_b = b - modulus if b & sign else b
    signed_difference = signed_a - signed_b
    overflow = not (-sign <= signed_difference < sign)
    # Borrow out of bit three is independently determined by low nibbles.
    auxiliary = (a & 15) < (b & 15)
    return (int(a < b) | ((value & 255).bit_count() % 2 == 0) << 2 |
            int(auxiliary) << 4 | (value == 0) << 6 | bool(value & sign) << 7 |
            int(overflow) << 11)


def write(original, value, width):
    low = value % (1 << width)
    return low if width == 32 else original - original % (1 << width) + low


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 1024 and len(results) == 2
    assert not [r for r in rows if r['record'] in ('log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['error'] for r in rows if r['record'] == 'error'] == ['RuntimeError:guest failed; see linux-console.log.gz']
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['1']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 2
    assert all(int(row[k]) == v for row in setup for k, v in dict(
        online_cpus=4, forms=4, widths=4, modes=8, trials=2, sahf_supported=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage = set()
    writes32, partial_writes, retained32 = 0, 0, 0
    for r in data:
        context, width, form, mode, trial = (r[k] for k in ('context', 'width', 'form', 'mode', 'trial'))
        key = r['invocation'], context, width, form, mode, trial
        assert key not in coverage
        coverage.add(key)
        mask, sign = (1 << width) - 1, 1 << (width - 1)
        a, d = [(0, 0), (0, 1), (1, 0), (sign, sign - 1),
                (sign - 1, sign), (mask, mask), (mask, 0), (16, 15)][mode]
        source = 0x123456789abcdef0 & mask
        initial = dict(a=a | (0xdecafbad12340000 & ~mask),
                       d=d | (0x876543219abc0000 & ~mask),
                       s=source | (0x1122334455660000 & ~mask))
        assert all(r['input_' + k] == v for k, v in initial.items())
        # Read the original physical register map before applying either write.
        destination_reg = 'a' if form == 2 else 'd'
        source_reg = ('s', 'a', 's', 'd')[form]
        old_destination = initial[destination_reg] & mask
        old_source = initial[source_reg] & mask
        equal = a == old_destination
        assert r['comparison_equal'] == int(equal)
        # Preserve the rejected unconditional-destination-write hypothesis.
        hypothesis_d = (initial['d'] if form == 2 else
                        write(initial['d'], old_source if equal else old_destination, width))
        expected, written = initial.copy(), set()
        if equal:
            expected[destination_reg] = write(initial[destination_reg], old_source, width)
            written.add(destination_reg)
        else:
            expected['a'] = write(initial['a'], old_destination, width)
            written.add('a')
        assert r['expected_d'] == hypothesis_d
        assert r['a'] == r['expected_a'] == expected['a']
        assert r['d'] == expected['d'] and r['s'] == expected['s']
        expected_model_error = int(width == 32 and not equal)
        assert r['value_errors'] == expected_model_error
        assert (r['d'] != r['expected_d']) == bool(expected_model_error)
        flags = compare_flags(a, old_destination, width)
        assert r['returned'] == r['expected_flags'] == flags
        assert bool(flags & 64) == equal
        seed = 0x40 if trial else 0x895
        assert r['initial_arithmetic'] == r['armed'] == seed
        for reg in written:
            if width == 32:
                assert r[reg] >> 32 == 0
                writes32 += 1
            if width in (8, 16):
                assert (r[reg] & ~mask) == (initial[reg] & ~mask)
                partial_writes += 1
        if width == 32:
            for reg in set(initial) - written:
                assert r[reg] == initial[reg] and r[reg] >> 32 != 0
                retained32 += 1
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        for name in ('flag_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(i, c, w, f, m, t) for i in (1, 2) for c in range(2) for w in (8, 16, 32, 64)
                        for f in range(4) for m in range(8) for t in range(2)}
    totals_by_invocation = {}
    for invocation in (1, 2):
        group = [r for r in data if r['invocation'] == invocation]
        totals = dict(cases=len(group), interrupts=sum(r['context'] for r in group),
                      successes=sum(r['comparison_equal'] for r in group),
                      mismatches=sum(not r['comparison_equal'] for r in group),
                      failed32_destination_clears=sum(r['width'] == 32 and not r['comparison_equal'] and r['d'] >> 32 == 0 for r in group),
                      failed32_accumulator_clears=sum(r['width'] == 32 and not r['comparison_equal'] and r['a'] >> 32 == 0 for r in group),
                      failures=sum(r['value_errors'] for r in group))
        result_row = next(r for r in results if int(r['invocation']) == invocation)
        assert all(int(result_row[k]) == v for k, v in totals.items())
        assert totals == dict(cases=512, interrupts=256, successes=224, mismatches=288,
                              failed32_destination_clears=0, failed32_accumulator_clears=72, failures=72)
        totals_by_invocation[invocation] = totals
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_CXREG_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 1028 and len(matches) == 3076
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
    assert cursor == 1028 and states == tails == 1024
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals_by_invocation=totals_by_invocation, rows=len(rows), raw_records=len(matches),
                   zero_extended_32bit_writes=writes32, retained_32bit_registers=retained32,
                   preserved_upper_8_16bit_writes=partial_writes,
                   successful32_untouched_accumulators=sum(r['width'] == 32 and r['comparison_equal'] and r['form'] != 2 for r in data),
                   accumulator_destination_successes=sum(r['form'] == 2 and r['comparison_equal'] for r in data),
                   zf_set_with_nonzero_final_destination=sum(bool(r['returned'] & 64) and bool(r['a' if r['form'] == 2 else 'd'] & ((1 << r['width']) - 1)) for r in data),
                   failed32_untouched_destinations=sum(r['width'] == 32 and not r['comparison_equal'] and r['d'] == r['input_d'] for r in data),
                   rejected_hypothesis_cases=sum(r['value_errors'] for r in data),
                   signed_overflow_cases=sum(bool(r['returned'] & 2048) for r in data),
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   maximum_message_characters=max(len(m[0]) for m in matches),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for form in range(4):
            timings = [r['elapsed'] for r in data if r['context'] == context and r['form'] == form]
            summary['timing_ns'][f'context{context}_form{form}'] = dict(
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
