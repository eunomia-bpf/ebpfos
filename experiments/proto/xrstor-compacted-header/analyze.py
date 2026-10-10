#!/usr/bin/env python3
"""Audit standard and compacted XRSTOR headers without predicting fault priority."""
import argparse
from collections import Counter
import csv
import gzip
import itertools
import json
from pathlib import Path
import re
import statistics
import tarfile


def analyze(out):
    here = Path(__file__).resolve().parent
    rows = [r for r in csv.DictReader((here / 'measurements.csv').open()) if r['run'] == out.name]
    assert not [r for r in rows if r['record'] in ('error', 'build_notice', 'log_loss', 'log_truncation', 'recovery', 'transport_notice')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']
    assert len(setups) == 1 and setups[0]['invocation'] == '1'
    setup = {k: int(v) for k, v in setups[0].items() if v and v.isdecimal()}
    expected = dict(online_cpus=4, layouts=3, variants=7, slots=3, trials=8, supported=1, enabled=1,
                    compacted_supported=1, supported_mask=7, xcr0=7, enabled_size=832, avx_offset=576, avx_size=256,
                    guard_unmapped=1, setup_errors=0)
    assert all(setup[k] == v for k, v in expected.items())
    bases = [setup[k] for k in ('original_base', 'prepared_base', 'page_base')]
    assert len(set(bases)) == 3 and all(b % 4096 == 0 for b in bases)
    masks, headers, copied = [2, 4, 7], [0, 0, 0, 7, 4, 0, 4], [832, 576, 640]
    formats = [0, (1 << 63) | 3, (1 << 63) | 7, (1 << 63) | 7, (1 << 63) | 4, 1 << 63, (1 << 63) | 3]
    seeds = [0x1122334455667788, 0x99aabbccddeeff00, 0x5162738495a6b7c8, 0xd9eafb0c1d2e3f40]
    others = [0x2132435465768798, 0x89bacbdcedfe0f10, 0x61728394a5b6c7d8, 0xc9daebfc0d1e2f30]
    data = [{k: int(v) if v and re.fullmatch(r'-?\d+', v) else v for k, v in r.items()} for r in rows if r['record'] == 'case']
    assert len(data) == 504
    coverage = set()
    for r in data:
        layout, variant, slot, trial = (r[k] for k in ('layout', 'variant', 'slot', 'trial'))
        key = layout, variant, slot, trial
        assert key not in coverage and r['invocation'] == 1
        coverage.add(key)
        mask, header = masks[slot], headers[variant]
        offset = 0 if layout == 0 else 4096 - copied[layout]
        assert r['mask'] == mask and r['prepared_header'] == header and r['prepared_format'] == formats[variant] and r['offset'] == offset and r['copied'] == copied[layout]
        assert r['original_header'] == 6 and r['fault'] in (0, 1)
        assert r['ax_input'] == mask and r['dx_input'] == r['dx_after'] == 0
        assert r['address'] == r['address_after'] == setup['page_base'] + offset
        assert r['ax_after'] in (13, 14) if r['fault'] else r['ax_after'] == mask
        if r['fault'] and r['ax_after'] == 14:
            assert setup['page_base'] + 4096 <= r['cr2_after'] < setup['page_base'] + 8192
            assert r['fault_offset'] == r['cr2_after'] - r['address']
            assert r['guard_delta'] == r['cr2_after'] - setup['page_base'] - 4096
        else:
            assert r['cr2_after'] == r['cr2_before'] and r['fault_offset'] == r['guard_delta'] == 0
        assert r['cr4_before'] == r['cr4_after'] and r['cr4_before'] & (1 << 18)
        assert r['xcr0_before'] == r['xcr0_after'] == 7
        assert r['armed'] == r['returned'] and not r['armed'] & 512
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == 1
        assert r['task_pc'] == r['pc'] == r['pc_after'] == 513
        assert r['hard'] == r['hard_after'] == r['irq_disabled'] == r['irq_after'] == r['pf_disabled'] == r['pf_after'] == r['usable'] == r['usable_after'] == 0
        assert r['window_irq'] == 1
        assert r['mxcsr_before'] == r['mxcsr_restored'] == r['caller_mxcsr'] == 0x5f80
        for i in range(4):
            pattern, replacement = seeds[i] ^ (trial << 48), others[i] ^ (trial << 48)
            bit = 2 if i < 2 else 4
            assert r[f'pattern{i}'] == r[f'before{i}'] == r[f'restored{i}'] == r[f'caller{i}'] == pattern
            assert r[f'replacement{i}'] == replacement
            if not r['fault']:
                assert r[f'after{i}'] == (pattern if not mask & bit else replacement if header & bit else 0)
        if not r['fault']:
            expected_mxcsr = 0x3f80 if not formats[variant] else 0x5f80 if not mask & 2 else 0x3f80 if header & 2 else 0x1f80
            assert r['mxcsr_after'] == expected_mxcsr
        for k in ('value_errors', 'flag_errors', 'context_errors', 'memory_changed'):
            assert r[k] == 0
    assert coverage == set(itertools.product(range(3), range(7), range(3), range(8)))
    totals = dict(cases=len(data), pf_cases=sum(r['fault'] and r['ax_after'] == 14 for r in data), gp_cases=sum(r['fault'] and r['ax_after'] == 13 for r in data), successes=sum(not r['fault'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']
    assert len(results) == 1 and results[0]['invocation'] == '1'
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_RESTORE_COMPACT_(SETUP|CASE|STATE|FAULT|BEFORE|AFTER|TAIL|CHECK|RESULT) (.*)', raw))
    assert len(matches) == 3530
    cursor, preceding, parts = 0, None, Counter()
    for match in matches:
        if match[1] in ('STATE', 'FAULT', 'BEFORE', 'AFTER', 'TAIL', 'CHECK'):
            assert preceding is not None
            row = preceding
            parts[match[1]] += 1
        else:
            row = semantic[cursor]
            cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE':
                preceding = row
        for k, v in re.findall(r'(\w+)=([\w.-]+)', match[2]):
            assert row[k] == v
    assert cursor == 506 and all(parts[k] == 504 for k in ('STATE', 'FAULT', 'BEFORE', 'AFTER', 'TAIL', 'CHECK'))
    files = list(out.glob('*.gz'))
    for path in files:
        gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), csv_bytes=(here / 'measurements.csv').stat().st_size,
                   raw_records=len(matches), maximum_message_characters=max(len(m[0]) for m in matches), gzip_files_checked=len(files), setup=setup,
                   pc_counts=dict(Counter(r['pc'] for r in data)), cr4_values=sorted({r['cr4_before'] for r in data}),
                   fault_offsets=dict(Counter(r['fault_offset'] for r in data if r['fault'] and r['ax_after'] == 14)),
                   guard_deltas=dict(Counter(r['guard_delta'] for r in data if r['fault'] and r['ax_after'] == 14)),
                   fault_ymm_unchanged=sum(r['fault'] and all(r[f'after{i}'] == r[f'pattern{i}'] for i in range(4)) for r in data),
                   fault_mxcsr_values=sorted({r['mxcsr_after'] for r in data if r['fault']}),
                   notices=[r['notice'] for r in rows if r['record'] == 'notice'],
                   guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))], groups={}, timings={})
    for layout, variant, slot in itertools.product(range(3), range(7), range(3)):
        selected = [r for r in data if (r['layout'], r['variant'], r['slot']) == (layout, variant, slot)]
        outcomes = {}
        for half, indexes in [('low', range(2)), ('high', range(2, 4))]:
            counts = Counter()
            for r in selected:
                after = [r[f'after{i}'] for i in indexes]
                state = 'original' if after == [r[f'pattern{i}'] for i in indexes] else 'replacement' if after == [r[f'replacement{i}'] for i in indexes] else 'zero' if after == [0, 0] else 'other'
                counts[state] += 1
            outcomes[half] = dict(counts)
        summary['groups'][f'layout{layout}_variant{variant}_slot{slot}'] = dict(cases=len(selected), faults=sum(r['fault'] for r in selected), outcomes=outcomes,
                          fault_offsets=sorted({r['fault_offset'] for r in selected if r['fault'] and r['ax_after'] == 14}), fault_vectors=sorted({r['ax_after'] for r in selected if r['fault']}), guard_deltas=sorted({r['guard_delta'] for r in selected if r['fault']}),
                          mxcsr_values=sorted({r['mxcsr_after'] for r in selected}))
    for label, selected in [('success', [r for r in data if not r['fault']]), ('page_fault', [r for r in data if r['fault'] and r['ax_after'] == 14]), ('general_protection', [r for r in data if r['fault'] and r['ax_after'] == 13])]:
        times = [r['elapsed_ns'] for r in selected]
        summary['timings'][label] = dict(cases=len(selected), median=statistics.median(times), minimum=min(times), maximum=max(times))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded))
    print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
