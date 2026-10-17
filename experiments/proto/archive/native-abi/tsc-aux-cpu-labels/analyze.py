#!/usr/bin/env python3
"""Recompute label/CPU disagreements and compare the CSV with all raw records."""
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
    assert not [r for r in rows if r['record'] in ('error', 'log_loss', 'log_truncation', 'build_notice', 'recovery')]
    assert [r['status'] for r in rows if r['record'] == 'exit'] == ['0']
    setups = [r for r in rows if r['record'] == 'setup']; assert len(setups) == 1
    assert all(int(setups[0][k]) == v for k, v in dict(online_cpus=4, slots=4, trials=8,
        supported_rdpid=1, supported_rdtscp=1, setup_errors=0).items())
    labels = [0, 1, 0x12345678, 0xffffffff]
    data = [{k: int(v) if v and re.fullmatch(r'\d+', v) else v for k, v in r.items()}
            for r in rows if r['record'] == 'case']
    assert len(data) == 256
    coverage = set()
    for r in data:
        cpu, context, slot, trial = (r[k] for k in ('target_cpu', 'context', 'slot', 'trial'))
        key = cpu, context, slot, trial
        assert key not in coverage and r['invocation'] == 1; coverage.add(key)
        assert r['label'] == r['pid'] == r['cx'] == labels[slot]
        assert r['sentinel'] == 0xdecafbad12345678 and r['ax'] >> 32 == r['dx'] >> 32 == 0
        assert r['saved'] == r['original_pid'] == r['restored_pid'] == r['msr_after']
        assert r['mismatch'] == (labels[slot] != cpu) and r['outside'] == (labels[slot] >= 4)
        assert r['armed'] == r['returned'] and r['armed'] & 512 == 0
        assert r['task_cpu'] == r['cpu'] == r['cpu_after'] == cpu and r['task_pc'] == 1
        assert r['pc_after'] == r['pc'] and r['hard_after'] == r['hard']
        assert r['irq_after'] == r['irq_disabled'] and r['pf_disabled'] == r['pf_after'] == 0
        assert bool(r['hard']) == bool(r['irq_disabled']) == bool(context) and r['window_irq'] == 1
        if not context: assert r['pc'] == 1
        for k in ('value_errors', 'flag_errors', 'context_errors', 'timeout'): assert r[k] == 0
    assert coverage == set(itertools.product(range(4), range(2), range(4), range(8)))
    totals = dict(cases=256, interrupts=128, mismatches=sum(r['mismatch'] for r in data),
                  outside=sum(r['outside'] for r in data), failures=0)
    results = [r for r in rows if r['record'] == 'result']; assert len(results) == 1
    assert all(int(results[0][k]) == v for k, v in totals.items())
    with tarfile.open(out / 'guest-logs.tar.gz') as archive:
        raw = archive.extractfile('kernel.log').read().decode()
    semantic = [r for r in rows if r['record'] in ('setup', 'case', 'result')]
    matches = list(re.finditer(r'PX3_TSCAUX_(SETUP|CASE|STATE|TAIL|RESULT) (.*)', raw))
    assert len(matches) == 770
    cursor, preceding, states, tails = 0, None, 0, 0
    for match in matches:
        if match[1] in ('STATE', 'TAIL'):
            assert preceding is not None; row = preceding
            states += match[1] == 'STATE'; tails += match[1] == 'TAIL'
        else:
            row = semantic[cursor]; cursor += 1
            assert match[1].lower() == row['record']
            if match[1] == 'CASE': preceding = row
        for k, v in re.findall(r'(\w+)=([\w.-]+)', match[2]): assert row[k] == v
    assert cursor == 258 and states == tails == 256
    files = list(out.glob('*.gz'))
    for path in files: gzip.decompress(path.read_bytes())
    summary = dict(run=out.name, totals=totals, csv_rows=len(rows), csv_bytes=(here / 'measurements.csv').stat().st_size,
        raw_records=len(matches), maximum_message_characters=max(len(m[0]) for m in matches),
        gzip_files_checked=len(files), task_pc_counts=dict(Counter(r['pc'] for r in data if not r['context'])),
        hard_pc_counts=dict(Counter(r['pc'] for r in data if r['context'])),
        original_labels={cpu: sorted({r['saved'] for r in data if r['cpu'] == cpu}) for cpu in range(4)},
        notices=[r['notice'] for r in rows if r['record'] == 'notice'],
        guest_warnings=[line for line in raw.splitlines() if any(t in line for t in ('WARNING:', 'BUG:', 'clocksource: Watchdog'))],
        groups={})
    for context, slot in itertools.product(range(2), range(4)):
        selected = [r for r in data if (r['context'], r['slot']) == (context, slot)]
        times = [r['elapsed_ns'] for r in selected]; waits = [r['wait_ns'] for r in selected]
        summary['groups'][f'context{context}_slot{slot}'] = dict(cases=len(selected),
            returned_labels=sorted({r['pid'] for r in selected}), actual_cpus=sorted({r['cpu'] for r in selected}),
            mismatches=sum(r['mismatch'] for r in selected), outside=sum(r['outside'] for r in selected),
            operation_ns=dict(median=statistics.median(times), minimum=min(times), maximum=max(times)),
            wait_ns=dict(median=statistics.median(waits), minimum=min(waits), maximum=max(waits)))
    encoded = (json.dumps(summary, indent=2) + '\n').encode()
    (out / 'audit-summary.json.gz').write_bytes(gzip.compress(encoded)); print(encoded.decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    analyze(parser.parse_args().out.resolve())
