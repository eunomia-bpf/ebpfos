#!/usr/bin/env python3
"""Check native BZHI and actual SHLX/NOT/AND using bit-position selection."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def select_bits(value, width, limit):
    return sum((1 << bit) for bit in range(width) if bit < limit and value & (1 << bit))


def flags(result, width, carry, parity_defined):
    return (carry | (int(result == 0) << 6) | (((result >> (width - 1)) & 1) << 7)
            | ((int((result & 255).bit_count() % 2 == 0) << 2) if parity_defined else 0))


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 576 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(
        online_cpus=4, forms=2, widths=2, modes=6, indices=12, trials=2,
        bmi2_supported=1, sahf_supported=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage = set()
    by_input = {}
    for r in data:
        context, width, mode, index_slot, trial = (r[k] for k in ('context', 'width', 'mode', 'index_slot', 'trial'))
        key = (context, width, mode, index_slot, trial)
        assert key not in coverage
        coverage.add(key)
        by_input[key] = r
        modulus, sign = 1 << width, 1 << (width - 1)
        mask = modulus - 1
        sources = [0, mask, sign, sign - 1, 0xaaaaaaaaaaaaaaaa & mask, 1]
        indices = [0, 1, width - 1, width, width + 1, 127, 255, 256, 257, 256 + width, 511, 512]
        source, count = sources[mode], 0x123456789abc0000 | indices[index_slot]
        assert r['initial'] == 0xdecafbad12345678
        assert r['source_input'] == source | (0x123456789abc0000 & ~mask)
        assert r['count_input'] == count
        index_byte, shift_count = count % 256, count % width
        assert r['index_byte'] == index_byte and r['shift_count'] == shift_count
        output = select_bits(source, width, index_byte)
        folded = select_bits(source, width, shift_count)
        assert r['output'] == r['expected_output'] == output
        assert r['folded_output'] == r['folded_expected_output'] == folded
        expected, folded_expected = flags(output, width, int(index_byte >= width), False), flags(folded, width, 0, True)
        assert r['flag_mask'] == 0x8c1 and r['folded_flag_mask'] == 0x8c5
        assert r['expected_arithmetic'] == expected and r['folded_expected_arithmetic'] == folded_expected
        assert r['returned_arithmetic'] & 0x8c1 == expected
        assert r['folded_arithmetic'] & 0x8c5 == folded_expected
        seed = 0x40 if trial else 0x895
        assert r['initial_arithmetic'] == r['armed_arithmetic'] == r['folded_armed'] == seed
        assert r['source_output'] == r['folded_source_output'] == r['source_input']
        assert r['count_output'] == r['folded_count_output'] == count
        difference = (expected ^ folded_expected) & 0x8c1
        assert r['flag_difference'] == difference
        assert r['value_difference'] == int(output != folded)
        if index_byte < width:
            assert output == folded and difference == 0
        else:
            assert difference & 1
        if width == 32:
            assert r['output'] >> 32 == r['folded_output'] >> 32 == 0
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        for name in ('value_errors', 'flag_errors', 'source_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, w, m, i, t) for c in range(2) for w in (32, 64)
                        for m in range(6) for i in range(12) for t in range(2)}
    # Repeated low-byte indices must give the same BZHI result and defined flags.
    equivalent_index_pairs = 0
    for r in data:
        other_slot = {7: 0, 8: 1, 9: 3, 10: 6, 11: 0}.get(r['index_slot'])
        if other_slot is None:
            continue
        other = by_input[(r['context'], r['width'], r['mode'], other_slot, r['trial'])]
        assert r['output'] == other['output']
        assert r['returned_arithmetic'] & 0x8c1 == other['returned_arithmetic'] & 0x8c1
        equivalent_index_pairs += 1
    totals = dict(cases=576, interrupts=sum(r['context'] for r in data),
                  values_different=sum(r['value_difference'] for r in data),
                  flags_different=sum(bool(r['flag_difference']) for r in data),
                  same_value_flags_different=sum(not r['value_difference'] and bool(r['flag_difference']) for r in data),
                  out_of_width_cases=sum(r['index_byte'] >= r['width'] for r in data), failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    semantic_lines = list(re.finditer(r'PX3_BZHI_(SETUP|CASE|RESULT) (.*)', raw))
    assert len(semantic_lines) == len(semantic_rows) == 578
    for match, row in zip(semantic_lines, semantic_rows):
        assert match[1].lower() == row['record']
        for key, value in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[key] == value
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=578,
                   equivalent_index_pairs=equivalent_index_pairs,
                   in_width_agreements=sum(r['index_byte'] < r['width'] for r in data),
                   zero_extended_32bit_writes=2 * sum(r['width'] == 32 for r in data),
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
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
