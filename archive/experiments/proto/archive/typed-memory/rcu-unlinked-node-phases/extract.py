#!/usr/bin/env python3
"""Extract actual native RCU observations and the confined wrong-reuse control."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return gzip.open(path, 'rt').read()


def fields(line):
    return dict(re.findall(r'(\w+)=(-?\d+)', line))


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
    rows = [fields(l) for l in log.splitlines() if 'PX_RCU_NODE family=' in l]
    summary = fields(next(l for l in log.splitlines() if 'PX_RCU_NODE_RESULT ' in l))
    assert len(rows) == int(summary['cases']) == 64
    assert {(int(r['family']), int(r['operation']), int(r['early']), int(r['repeat'])) for r in rows} == {
        (f, o, e, n) for f in range(2) for o in range(2) for e in range(2) for n in range(8)}
    for r in rows:
        f, o, e = (int(r[k]) for k in ['family', 'operation', 'early'])
        end = '-1' if f else '-2'
        assert r['bad'] == r['error'] == r['context_bad'] == r['joined'] == '0'
        assert r['updater_cpu'] == '2' and r['reader_cpu'] == '0' and int(r['reader_preempt']) > 0
        assert r['callback_held'] == '0' and r['callback_final'] == '1' and r['callback_release'] == '2'
        assert r['held0'] == '1'
        assert r['held1'] == (('-1' if f else '1') if e else '2')
        assert r['held2'] == (('-1' if f else '1') if e else end)
        assert r['new0'] == '0' and r['new1'] == ('3' if o else '2')
        assert r['new2'] == ('2' if o else end) and r['new3'] == (end if o else '-9')
        assert int(r['new_count']) == (3 if o else 2)
        assert int(r['back_poison']) == (not e)
        assert int(r['back_null']) == (f and e)
        assert int(r['back_self']) == (not f and e)
        for k in ['post_next_null', 'post_back_null']:
            assert int(r[k]) == f
        for k in ['post_next_self', 'post_back_self']:
            assert int(r[k]) == (not f)
        r.update(family_name='hlist' if f else 'list',
                 operation_name='replace' if o else 'delete',
                 policy='early_reset' if e else 'retain_until_grace',
                 retained_tail=int(r['held1'] == '2'), raw=(raw / 'native/kernel.log.gz').as_posix())
    assert summary['failures'] == summary['affinity_restore'] == '0'
    for command in ['insmod', 'rmmod']:
        assert read(raw / f'native/{command}.rc.gz').strip() == '0'
    assert not any(s in log for s in ['WARNING:', 'Oops:', 'BUG:'])
    table('cases.csv', rows)
    matrix = []
    for f in range(2):
        for o in range(2):
            for e in range(2):
                cohort = [r for r in rows if (int(r['family']), int(r['operation']), int(r['early'])) == (f, o, e)]
                first = cohort[0]
                matrix.append(dict(family=first['family_name'], operation=first['operation_name'], policy=first['policy'],
                                   cases=len(cohort), held_chain='/'.join(first[k] for k in ['held0', 'held1', 'held2']),
                                   published_chain='/'.join(first[k] for k in ['new0', 'new1', 'new2', 'new3']),
                                   retained_tail=sum(int(r['retained_tail']) for r in cohort),
                                   back_poison=sum(int(r['back_poison']) for r in cohort),
                                   back_null=sum(int(r['back_null']) for r in cohort),
                                   back_self=sum(int(r['back_self']) for r in cohort),
                                   callback_while_held=sum(int(r['callback_held']) for r in cohort),
                                   callback_after_release=sum(int(r['callback_final']) for r in cohort),
                                   failures=sum(int(r['bad']) for r in cohort)))
    table('matrix.csv', matrix)
    summary.update(retained_tail=sum(int(r['retained_tail']) for r in rows),
                   early_reset_tail_lost=sum(r['early'] == '1' and r['retained_tail'] == 0 for r in rows),
                   callback_while_held=sum(int(r['callback_held']) for r in rows),
                   completed_callbacks=sum(int(r['callback_final']) for r in rows),
                   bpf_loads=0, bpf_executions=0, raw=raw.as_posix())
    table('summary.csv', [summary])
    command = json.loads(read(raw / 'native-command.json.gz'))
    args = command['argv']
    table('guest.csv', [dict(image=args[args.index('-kernel') + 1], image_sha256=command['image_sha256'],
                            vcpus=args[args.index('-smp') + 1], version=read(raw / 'native/version.gz').strip(),
                            raw=(raw / 'native-serial.log.gz').as_posix())])
    print('64 cases: 32 retained tails, 32 changed by early reset; zero unexpected failures')
    print('CSV bytes:', sum((HERE / n).stat().st_size for n in ['cases.csv', 'matrix.csv', 'summary.csv', 'guest.csv']))


if __name__ == '__main__':
    main()
