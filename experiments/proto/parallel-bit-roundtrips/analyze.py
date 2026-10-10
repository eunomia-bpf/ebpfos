#!/usr/bin/env python3
"""Audit native bit packing/scattering using ordered mask positions."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import statistics
import tarfile


def extract(value, positions):
    return sum(((value >> bit) & 1) << rank for rank, bit in enumerate(positions))


def deposit(value, positions):
    return sum(((value >> rank) & 1) << bit for rank, bit in enumerate(positions))


def analyze(out):
    here = Path(__file__).resolve().parent
    with (here / 'measurements.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['run'] == out.name]
    cases = [r for r in rows if r['record'] == 'case']
    results = [r for r in rows if r['record'] == 'result']
    assert len(cases) == 384 and len(results) == 1
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setup = [r for r in rows if r['record'] == 'setup']
    assert len(setup) == 1
    assert all(int(setup[0][k]) == v for k, v in dict(
        online_cpus=4, forms=4, widths=2, modes=6, masks=8, trials=2,
        bmi2_supported=1, sahf_supported=1).items())
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()} for r in cases]
    coverage = set()
    for r in data:
        context, width, mode, slot, trial = (r[k] for k in ('context', 'width', 'mode', 'mask_slot', 'trial'))
        key = (context, width, mode, slot, trial)
        assert key not in coverage
        coverage.add(key)
        word_mask, sign = (1 << width) - 1, 1 << (width - 1)
        half_mask = (1 << (width // 2)) - 1
        sources = [0, 1, word_mask, sign, 0xaaaaaaaaaaaaaaaa & word_mask, 0x0123456789abcdef & word_mask]
        masks = [0, 1, sign, 255, 0xaaaaaaaaaaaaaaaa & word_mask,
                 half_mask, word_mask ^ half_mask, word_mask]
        source, mask = sources[mode], masks[slot]
        assert r['initial'] == 0xdecafbad12345678
        assert r['source_input'] == source | (0x123456789abc0000 & ~word_mask)
        assert r['mask_input'] == mask | (0xfedcba9876540000 & ~word_mask)
        assert r['source_low'] == source and r['mask_low'] == mask
        positions = [bit for bit in range(width) if mask & (1 << bit)]
        assert r['population'] == len(positions)
        compact = (1 << len(positions)) - 1
        assert r['compact_mask'] == compact
        packed, scattered = extract(source, positions), deposit(source, positions)
        round_scattered, round_packed = deposit(packed, positions), extract(scattered, positions)
        assert round_scattered == source & mask
        assert round_packed == source & compact
        expected = (packed, scattered, round_scattered, round_packed)
        seed = 0x40 if trial else 0x895
        assert r['initial_arithmetic'] == seed
        for kind, result in enumerate(expected):
            assert r[f'output{kind}'] == r[f'expected{kind}'] == result
            assert r[f'source{kind}'] == r['source_input']
            assert r[f'mask{kind}'] == r['mask_input']
            assert r[f'armed{kind}'] == r[f'returned{kind}'] == seed
            if width == 32:
                assert r[f'output{kind}'] >> 32 == 0
        assert r['scatter_loses_value'] == int(round_scattered != source)
        assert r['gather_loses_value'] == int(round_packed != source)
        for before, after in [('cpu', 'cpu_after'), ('pc', 'pc_after'), ('hard', 'hard_after'),
                              ('irq_disabled', 'irq_after'), ('pf_disabled', 'pf_after')]:
            assert r[before] == r[after]
        assert r['task_cpu'] == r['cpu'] == 1 and r['task_pc'] == 1 and r['pf_disabled'] == 0
        assert bool(r['hard']) == bool(context) and r['irq_disabled'] == context
        assert (context and r['pc'] >= 65536) or (not context and r['pc'] == 1)
        for name in ('value_errors', 'flag_errors', 'source_errors', 'context_errors', 'timeout'):
            assert r[name] == 0
    assert coverage == {(c, w, m, s, t) for c in range(2) for w in (32, 64)
                        for m in range(6) for s in range(8) for t in range(2)}
    totals = dict(cases=384, interrupts=sum(r['context'] for r in data),
                  scatter_losses=sum(r['scatter_loses_value'] for r in data),
                  gather_losses=sum(r['gather_loses_value'] for r in data),
                  zero_results_with_zf_clear=sum(r[f'output{k}'] == 0 and not r[f'returned{k}'] & 64 for r in data for k in range(4)),
                  nonzero_results_with_zf_set=sum(r[f'output{k}'] != 0 and bool(r[f'returned{k}'] & 64) for r in data for k in range(4)),
                  failures=0)
    result = {k: int(v) for k, v in results[0].items() if v and re.fullmatch(r'\d+', v)}
    assert all(result[k] == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic_rows = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_BITS_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(semantic_rows) == 386 and len(matches) == 1154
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
    assert cursor == 386 and states == tails == 384
    gzips = list(out.glob('*.gz'))
    for path in gzips:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, rows=len(rows), raw_records=1154,
                   zero_extended_32bit_writes=4 * sum(r['width'] == 32 for r in data),
                   zero_mask_cases=sum(r['mask_low'] == 0 for r in data),
                   full_mask_cases=sum(r['mask_low'] == (1 << r['width']) - 1 for r in data),
                   zero_and_full_mask_arithmetic_checks=4 * sum(r['mask_slot'] in (0, 7) for r in data),
                   gzip_files_checked=len(gzips), notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   timer_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
                   maximum_message_characters=max(len(m[0]) for m in matches),
                   timing_ns={}, wait_ns={}, guest_warnings=[])
    for context in range(2):
        for kind in range(4):
            timings = [r[f'elapsed{kind}'] for r in data if r['context'] == context]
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
