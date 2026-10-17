#!/usr/bin/env python3
"""Extract native membership/field phases; no inferred verifier permission."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = [1, 2, 3, 7, 15, 31, 63]


def read(path):
    return gzip.open(path, 'rt').read()


def fields(line):
    return {key: int(value) for key, value in re.findall(r'(\w+)=(-?\d+)', line)}


def table(name, rows):
    with (HERE / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert (HERE / name).stat().st_size <= 1_000_000


def summarize(rows):
    return dict(cases=len(rows), zero_reports_empty=sum(r['zero_empty'] for r in rows),
                detached_reports_empty=sum(r['detached_empty'] for r in rows),
                detached_parent_color_equal=sum(r['detached_pc_equal'] for r in rows),
                detached_children_equal=sum(r['detached_left'] == r['before_left'] and
                                            r['detached_right'] == r['before_right'] for r in rows),
                cleared_self=sum(r['clear_self'] for r in rows),
                cleared_children_equal=sum(r['clear_children_equal'] for r in rows),
                cleared_any_child=sum(r['cleared_left'] >= 0 or r['cleared_right'] >= 0 for r in rows),
                cleared_two_children=sum(r['cleared_left'] >= 0 and r['cleared_right'] >= 0 for r in rows),
                linked_null_parent=sum(r['before_parent'] == -1 for r in rows),
                replacement_copy=sum(r['replacement_copy'] for r in rows),
                link_leaf_null=sum(r['link_leaf_null'] for r in rows),
                link_null_parent=sum(r['link_parent'] == -1 for r in rows),
                topology_checks=sum(r['topology_checks'] for r in rows),
                failures=sum(r['bad'] for r in rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    final = raw / 'corrected' if (raw / 'corrected').exists() else raw
    log = read(final / 'native/kernel.log.gz')
    rows = [fields(line) for line in log.splitlines() if 'PX_RB_REUSE size=' in line]
    result = fields(next(line for line in log.splitlines() if 'PX_RB_REUSE_RESULT ' in line))
    assert len(rows) == result['cases'] == 732 and result['failures'] == 0
    assert {(r['size'], r['order'], r['operation'], r['victim']) for r in rows} == {
        (size, order, operation, victim) for size in SIZES for order in range(3)
        for operation in range(2) for victim in range(size)}
    for row in rows:
        assert row['bad'] == row['zero_empty'] == row['before_empty'] == row['detached_empty'] == row['link_empty'] == row['restored_empty'] == 0
        assert row['zero_left'] == row['zero_right'] == row['zero_parent'] == -1
        assert row['detached_pc_equal'] == row['clear_self'] == row['clear_children_equal'] == row['cleared_empty'] == row['cleared_next_null'] == row['cleared_prev_null'] == row['link_leaf_null'] == 1
        assert row['cleared_parent'] == row['victim']
        assert row['before_left'] == row['detached_left'] == row['cleared_left']
        assert row['before_right'] == row['detached_right'] == row['cleared_right']
        assert row['before_parent'] == row['detached_parent']
        assert row['replacement_copy'] == row['operation'] and row['topology_checks'] == 4
        row.update(operation_name='replace' if row['operation'] else 'erase',
                   order_name=['ascending', 'descending', 'median_first'][row['order']],
                   raw=(final / 'native/kernel.log.gz').as_posix())
    for name in ['insmod', 'rmmod']:
        assert read(final / 'native' / (name + '.rc.gz')).strip() == '0'
    assert not any(message in log for message in ['WARNING:', 'Oops:', 'BUG:'])
    table('cases.csv', rows)
    matrix = []
    for operation in range(2):
        for order in range(3):
            group = [r for r in rows if r['operation'] == operation and r['order'] == order]
            matrix.append(dict(operation=group[0]['operation_name'], order=group[0]['order_name'],
                               **summarize(group)))
    table('matrix.csv', matrix)
    summary = summarize(rows)
    summary.update(bpf_loads=0, bpf_executions=0, raw=raw.as_posix())
    table('summary.csv', [summary])
    args = json.loads(read(final / 'native-command.json.gz'))['argv']
    table('guest.csv', [dict(image=args[args.index('-kernel')+1], kvm='-enable-kvm' in args,
                            vcpus=args[args.index('-smp')+1], memory_mib=args[args.index('-m')+1],
                            version=read(final / 'native/version.gz').strip(),
                            raw=(final / 'native-serial.log.gz').as_posix())])
    attempts = []
    if final != raw:
        path = raw / 'module-build.log.gz'
        initial = json.loads(read(path).split('\n', 1)[0])
        attempts.append(dict(attempt='initial', stage='module-build', rc=initial['rc'],
                             kvm_runs=0, cases=0, raw=path.as_posix()))
    attempts.append(dict(attempt='final', stage='native-guest', rc=0, kvm_runs=1,
                         cases=len(rows), raw=(final / 'native-serial.log.gz').as_posix()))
    table('attempts.csv', attempts)
    print(json.dumps(summary, indent=2))
    print('CSV bytes:', sum((HERE / name).stat().st_size for name in
                           ['cases.csv', 'matrix.csv', 'summary.csv', 'guest.csv', 'attempts.csv']))


if __name__ == '__main__':
    main()
