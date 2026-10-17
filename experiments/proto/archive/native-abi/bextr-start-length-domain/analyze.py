#!/usr/bin/env python3
"""Recompute extraction by selecting source bit positions, including invalid starts."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def extract_bits(source, width, start, length):
    return sum(1 << (bit - start) for bit in range(width)
               if start <= bit < start + length and source & (1 << bit))


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    truncation = [r for r in rows if r['record'] == 'log_truncation']
    initial_run = bool(truncation)
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 896 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'build_notice', 'recovery')]
    assert len(truncation) == int(initial_run)
    if initial_run:
        assert int(truncation[0]['retained_cases']) == 896
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(
        online_cpus=4, forms=2, widths=2, modes=4, ranges=14, variants=2, trials=2,
        bmi1_supported=1, bmi2_supported=1, sahf_supported=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage, by_input = set(), {}
    for r in data:
        context, width, mode, slot, variant, trial = (r[k] for k in
            ('context', 'width', 'mode', 'range_slot', 'control_variant', 'trial'))
        key = (context, width, mode, slot, variant, trial)
        assert key not in coverage
        coverage.add(key)
        by_input[key] = r
        mask, sign = (1 << width) - 1, 1 << (width - 1)
        sources = [0, mask, sign, 0xaaaaaaaaaaaaaaaa & mask]
        ranges = [(0, 0), (0, 1), (0, width), (0, width + 1), (0, 255),
                  (1, width), (width - 1, 1), (width - 1, 2), (width, 1),
                  (width, width), (width + 1, 1), (255, 255), (127, 0), (255, 0)]
        source = sources[mode]
        start, length = ranges[slot]
        upper = 0xfedcba9876540000 if variant else 0x123456789abc0000
        assert r['initial'] == 0xdecafbad12345678
        assert r['source_input'] == source | (0x123456789abc0000 & ~mask)
        assert r['control_input'] == upper | (length << 8) | start
        assert r['start_input'] == 0x123456789abc0000 | start
        assert r['length_input'] == 0xabcdef9876540000 | length
        assert r['start_byte'] == r['control_input'] % 256 == start
        assert r['length_byte'] == (r['control_input'] // 256) % 256 == length
        shift = start % width
        assert r['shift_count'] == shift
        output = extract_bits(source, width, start, length)
        # SHRX retains only source positions >= the wrapped start; BZHI then
        # keeps output positions below the low-byte length.
        folded = sum(1 << pos for pos in range(width)
                     if pos < length and pos + shift < width and source & (1 << (pos + shift)))
        assert r['output'] == r['expected_output'] == output
        assert r['folded_output'] == r['folded_expected_output'] == folded
        expected = int(output == 0) << 6
        folded_expected = int(length >= width) | (int(folded == 0) << 6) | (((folded >> (width - 1)) & 1) << 7)
        if not initial_run:
            assert r['flag_mask'] == 0x841 and r['folded_flag_mask'] == 0x8c1
            assert r['expected_arithmetic'] == expected and r['folded_expected_arithmetic'] == folded_expected
        assert r['returned_arithmetic'] & 0x841 == expected
        assert r['folded_arithmetic'] & 0x8c1 == folded_expected
        seed = 0x40 if trial else 0x895
        assert r['initial_arithmetic'] == r['armed_arithmetic'] == r['folded_armed'] == seed
        for name in ('source', 'control', 'start', 'length'):
            assert r[name + '_output'] == r['folded_' + name + '_output'] == r[name + '_input']
        difference = (expected ^ folded_expected) & 0x841
        if not initial_run:
            assert r['flag_difference'] == difference
            assert r['value_difference'] == int(output != folded)
        r['audited_flag_difference'] = difference
        r['audited_value_difference'] = int(output != folded)
        assert bool(difference & 1) == (length >= width)
        if start < width:
            assert output == folded
        else:
            assert output == 0
        if width == 32:
            assert r['output'] >> 32 == r['folded_output'] >> 32 == 0
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        if not initial_run:
            for name in ('value_errors', 'flag_errors', 'source_errors', 'context_errors', 'timeout'):
                assert r[name] == 0
        else:
            assert r['folded_elapsed_ns'] == r['wait_ns'] == r['context_errors'] == r['timeout'] == ''
    assert coverage == {(c, w, m, s, v, t) for c in range(2) for w in (32, 64)
                        for m in range(4) for s in range(14) for v in range(2) for t in range(2)}
    variant_pairs = 0
    for r in data:
        if r['control_variant']:
            continue
        other = by_input[(r['context'], r['width'], r['mode'], r['range_slot'], 1, r['trial'])]
        assert r['control_input'] & 65535 == other['control_input'] & 65535
        assert r['control_input'] >> 16 != other['control_input'] >> 16
        assert r['output'] == other['output'] and r['folded_output'] == other['folded_output']
        assert r['returned_arithmetic'] & 0x841 == other['returned_arithmetic'] & 0x841
        assert r['folded_arithmetic'] & 0x8c1 == other['folded_arithmetic'] & 0x8c1
        variant_pairs += 1
    totals = dict(cases=896, interrupts=sum(r['context'] for r in data),
                  values_different=sum(r['audited_value_difference'] for r in data),
                  flags_different=sum(bool(r['audited_flag_difference']) for r in data),
                  same_value_flags_different=sum(not r['audited_value_difference'] and bool(r['audited_flag_difference']) for r in data),
                  invalid_start_cases=sum(r['start_byte'] >= r['width'] for r in data),
                  clipped_length_cases=sum(r['start_byte'] < r['width'] and r['length_byte'] > r['width'] - r['start_byte'] for r in data),
                  failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    semantic_lines = list(re.finditer(r'PX3_BEXTR_(SETUP|CASE|TAIL|RESULT) (.*)', raw))
    expected_raw_records = 898 if initial_run else 1794
    assert len(semantic_rows) == 898 and len(semantic_lines) == expected_raw_records
    cursor, preceding_case, tails = 0, None, 0
    for match in semantic_lines:
        if match[1] == 'TAIL':
            assert preceding_case is not None
            row = preceding_case
            tails += 1
        else:
            row = semantic_rows[cursor]
            cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE':
                preceding_case = row
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    assert cursor == 898 and tails == (0 if initial_run else 896)
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=expected_raw_records,
                   complete_case_records=not initial_run, truncated_case_records=896 if initial_run else 0,
                   upper_control_pairs=variant_pairs,
                   zero_length_cases=sum(r['length_byte'] == 0 for r in data),
                   zero_extended_32bit_writes=2 * sum(r['width'] == 32 for r in data),
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    if not initial_run:
        for context in range(2):
            for field in ('elapsed_ns', 'folded_elapsed_ns'):
                timings = [r[field] for r in data if r['context'] == context]
                summary['timing_ns'][f'context{context}_{field}'] = dict(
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
