#!/usr/bin/env python3
"""Extract complete native search comparisons and distinct negative controls."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = [0, 1, 3, 7, 15, 31, 63, 127]
BUDGETS = [1, 2, 4, 8]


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


def summarize(rows):
    return dict(cases=len(rows), matches=sum(r['expected'] for r in rows),
                actions=sum(r['actions'] for r in rows), calls=sum(r['calls'] for r in rows),
                pending=sum(r['pending'] for r in rows), max_actions=max(r['actions'] for r in rows),
                max_search_actions=max(r['max_search_actions'] for r in rows),
                max_search_calls=max(r['max_search_calls'] for r in rows),
                max_height=max(r['height'] for r in rows),
                phase_reset_changes=sum(r['wrong_bad'] for r in rows),
                phase_reset_stalls=sum(r['wrong_stalled'] for r in rows),
                phase_reset_exercised=sum(r['wrong_resets'] > 0 for r in rows),
                failures=sum(r['bad'] for r in rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    final = raw / 'corrected' if (raw / 'corrected').exists() else raw
    log = read(final / 'native/kernel.log.gz')
    rows = [fields(line) for line in log.splitlines() if 'PX_INTERVAL size=' in line]
    result = fields(next(line for line in log.splitlines() if 'PX_INTERVAL_RESULT ' in line))
    assert len(rows) == result['cases'] == 3456 and result['failures'] == 0
    assert {(r['size'], r['order'], r['pattern'], r['query'], r['budget']) for r in rows} == {
        (size, order, pattern, query, budget) for size in SIZES for order in range(3)
        for pattern in range(3) for query in range(12) for budget in BUDGETS}
    for r in rows:
        assert r['observed'] == r['expected'] and r['bad'] == 0
        assert 1 <= r['max_work'] <= r['budget'] and r['state_bytes'] == 32
        assert r['actions'] == 1 + r['down'] + r['right'] + r['up'] + r['check']
        assert r['calls'] == r['pending'] + r['expected'] + 1
    # Quantum changes grouping only, never decisions or order of source work.
    for size in SIZES:
        for order in range(3):
            for pattern in range(3):
                for query in range(12):
                    group = [r for r in rows if (r['size'], r['order'], r['pattern'], r['query']) ==
                             (size, order, pattern, query)]
                    for field in ['expected', 'actions', 'down', 'right', 'up', 'check', 'max_search_actions']:
                        assert len({r[field] for r in group}) == 1
    for name in ['insmod', 'rmmod']:
        assert read(final / 'native' / (name + '.rc.gz')).strip() == '0'
    assert not any(message in log for message in ['WARNING:', 'Oops:', 'BUG:'])
    table('cases.csv', rows)
    table('matrix.csv', [dict(size=size, budget=budget,
                             **summarize([r for r in rows if r['size'] == size and r['budget'] == budget]))
                         for size in SIZES for budget in BUDGETS])
    valid = [r for r in rows if r['start'] <= r['last']]
    summary = dict(**summarize(rows), ordered_query_cases=len(valid),
                   reversed_query_cases=len(rows)-len(valid),
                   ordered_query_phase_reset_changes=sum(r['wrong_bad'] for r in valid),
                   state_bytes=32, bpf_loads=0, bpf_executions=0,
                   raw=raw.as_posix())
    table('summary.csv', [summary])
    args = json.loads(read(final / 'native-command.json.gz'))['argv']
    table('guest.csv', [dict(image=args[args.index('-kernel') + 1], kvm='-enable-kvm' in args,
                            vcpus=args[args.index('-smp') + 1], memory_mib=args[args.index('-m') + 1],
                            version=read(final / 'native/version.gz').strip(),
                            raw=(final / 'native-serial.log.gz').as_posix())])
    attempts = []
    if final != raw:
        initial = json.loads(read(raw / 'module-build.log.gz').split('\n', 1)[0])
        attempts.append(dict(attempt='initial', stage='module-build', rc=initial['rc'], kvm_runs=0,
                             cases=0, raw=(raw / 'module-build.log.gz').as_posix()))
    attempts.append(dict(attempt='corrected' if final != raw else 'final', stage='native-guest',
                         rc=0, kvm_runs=1, cases=len(rows), raw=(final / 'native-serial.log.gz').as_posix()))
    table('attempts.csv', attempts)
    print(json.dumps(summary, indent=2))
    print('CSV bytes:', sum(p.stat().st_size for p in HERE.glob('*.csv')))


if __name__ == '__main__':
    main()
