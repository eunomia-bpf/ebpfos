#!/usr/bin/env python3
"""Extract native XArray walk/phase observations from the retained KVM log."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHAPES = ['empty', 'head_value', 'sparse', 'dense', 'multi_index', 'track_free']


def read(path):
    return gzip.open(path, 'rt').read()


def fields(line):
    return {k: int(v) for k, v in re.findall(r'(\w+)=(-?\d+)', line)}


def table(name, rows):
    with (HERE / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert (HERE / name).stat().st_size <= 1_000_000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    log = read(raw / 'native/kernel.log.gz')
    rows = [fields(line) for line in log.splitlines() if 'PX_XA_CASE ' in line]
    summary = fields(next(line for line in log.splitlines() if 'PX_XA_RESULT ' in line))
    starts = [0, 1, 7, 63, 64, 4095, 4096, 4097, 262144, 1 << 40]
    keys = ['shape', 'mark', 'start', 'limit', 'positioned', 'quantum']
    assert len(rows) == summary['cases'] == 1440
    assert {tuple(r[k] for k in keys) for r in rows} == {
        (f, m, s, l, p, q) for f in range(6) for m in range(2)
        for s in starts for l in range(2) for p in range(2) for q in [1, 4, 16]}
    assert summary['failures'] == 0
    assert sum(r['wrong_diff'] for r in rows) == summary['wrong_differences']
    for r in rows:
        assert r['bad'] == r['context_bad'] == 0
        assert r['trace_equal'] == r['kernel_equal'] == 1
        assert r['events'] <= 256 and r['calls'] < 2048
        assert r['calls'] == r['pending'] + 1
        r.update(shape_name=SHAPES[r['shape']],
                 visits_over_height=int(r['visits'] > r['height']),
                 final_index_below_start=int(r['index'] < r['start']),
                 first_pending_later_nonnull=int(r['first_pending'] and r['answer'] != 0),
                 raw=(raw / 'native/kernel.log.gz').as_posix())
    for command in ['insmod', 'rmmod']:
        assert read(raw / f'native/{command}.rc.gz').strip() == '0'
    assert not any(s in log for s in ['WARNING:', 'Oops:', 'BUG:', 'watchdog'])
    table('cases.csv', rows)
    matrix = []
    for shape in range(6):
        for quantum in [1, 4, 16]:
            cohort = [r for r in rows if r['shape'] == shape and r['quantum'] == quantum]
            matrix.append(dict(shape=SHAPES[shape], quantum=quantum, cases=len(cohort),
                               failures=sum(r['bad'] for r in cohort),
                               pending_returns=sum(r['pending'] for r in cohort),
                               max_calls=max(r['calls'] for r in cohort),
                               max_visits=max(r['visits'] for r in cohort),
                               visits_over_height=sum(r['visits_over_height'] for r in cohort),
                               rewind_cases=sum(r['rewinds'] > 0 for r in cohort),
                               equal_index_transition_cases=sum(r['same_index'] > 0 for r in cohort),
                               wrong_advance_differences=sum(r['wrong_diff'] for r in cohort),
                               wrong_advance_unfinished=sum(not r['wrong_done'] for r in cohort),
                               first_pending_later_nonnull=sum(r['first_pending_later_nonnull'] for r in cohort)))
    table('matrix.csv', matrix)
    summary.update(pending_returns=sum(r['pending'] for r in rows),
                   max_calls=max(r['calls'] for r in rows), max_visits=max(r['visits'] for r in rows),
                   visits_over_height=sum(r['visits_over_height'] for r in rows),
                   rewind_cases=sum(r['rewinds'] > 0 for r in rows),
                   equal_index_transition_cases=sum(r['same_index'] > 0 for r in rows),
                   first_pending_later_nonnull=sum(r['first_pending_later_nonnull'] for r in rows),
                   wrong_advance_unfinished=sum(not r['wrong_done'] for r in rows),
                   bpf_loads=0, bpf_executions=0, raw=raw.as_posix())
    table('summary.csv', [summary])
    command = json.loads(read(raw / 'native-command.json.gz'))
    args = command['argv']
    table('guest.csv', [dict(image=args[args.index('-kernel') + 1], image_sha256=command['image_sha256'],
                            vcpus=args[args.index('-smp') + 1], version=read(raw / 'native/version.gz').strip(),
                            raw=(raw / 'native-serial.log.gz').as_posix())])
    print(json.dumps(summary, indent=2))
    print('CSV bytes:', sum((HERE / n).stat().st_size for n in ['cases.csv', 'matrix.csv', 'summary.csv', 'guest.csv']))


if __name__ == '__main__':
    main()
