#!/usr/bin/env python3
"""Extract the staged native reader observations; no admission/timing claims."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ['inactive', 'queued', 'running', 'odd_then_inactive',
         'odd_then_queued', 'odd_then_running', 'base_changes_during_odd_wait',
         'sequence_changes_before_validation', 'base_changes_before_validation',
         'queued_before_validation_with_changed_sequence']


def read(path):
    return gzip.open(path, 'rt').read()


def fields(line):
    return dict(re.findall(r'(\w+)=(-?\d+)', line))


def write(name, rows):
    with (HERE / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert (HERE / name).stat().st_size <= 1_000_000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    rows, summaries, guests, shapes = [], [], [], []
    labels = ['native'] + (['separate'] if (raw / 'separate').exists() else [])
    for label in labels:
        log = read(raw / label / 'kernel.log.gz')
        cohort = [fields(l) for l in log.splitlines() if 'PX_TIMER_CASE ' in l]
        result = fields(next(l for l in log.splitlines() if 'PX_TIMER_RESULT ' in l))
        disassembly = 'module-noinline-disassembly.log.gz' if label == 'separate' else 'module-disassembly.log.gz'
        code = read(raw / disassembly)
        separate = int('<bounded_reader>:' in code)
        if label == 'separate':
            assert separate == 1 and '<source_reader>:' in code
        assert len(cohort) == int(result['cases']) == 120
        assert {(int(r['kind']), int(r['quantum']), int(r['hold'])) for r in cohort} == {
            (k, q, h) for k in range(10) for q in [1, 4, 16] for h in [1, 17, 65, 257]}
        for r in cohort:
            assert r['answer'] == r['source'] == r['kernel']
            assert r['bad'] == r['context_bad'] == '0' and r['trace_equal'] == '1'
            assert r['pc'] == '1'
            assert int(r['calls']) == int(r['pending']) + 1
            assert int(r['cap_false_negative']) == (r['first'] == '-1' and r['answer'] == '1')
            assert int(r['calls']) == (int(r['phases']) + int(r['quantum']) - 1) // int(r['quantum'])
            r.update(shape=NAMES[int(r['kind'])], guest=label, separate_step_function=separate)
        assert sum(int(r['cap_false_negative']) for r in cohort) == int(result['cap_false_negatives'])
        assert result['failures'] == '0' and result['state_bytes'] == '24'
        assert not any(s in log for s in ['WARNING:', 'Oops:', 'BUG:'])
        for command in ['insmod', 'rmmod']:
            assert read(raw / f'{label}/{command}.rc.gz').strip() == '0'
        rows.extend(cohort)
        for kind, name in enumerate(NAMES):
            selected = [r for r in cohort if int(r['kind']) == kind]
            shapes.append(dict(guest=label, kind=kind, shape=name, cases=len(selected), answer=selected[0]['answer'],
                           min_calls=min(int(r['calls']) for r in selected),
                           max_calls=max(int(r['calls']) for r in selected),
                           min_polls=min(int(r['polls']) for r in selected),
                           max_polls=max(int(r['polls']) for r in selected),
                           pending_returns=sum(int(r['pending']) for r in selected),
                           first_pending_later_true=sum(int(r['cap_false_negative']) for r in selected),
                           trace_mismatches=sum(r['trace_equal'] != '1' for r in selected),
                               failures=sum(int(r['bad']) for r in selected)))
        result.update(pending_returns=sum(int(r['pending']) for r in cohort),
                      max_calls=max(int(r['calls']) for r in cohort),
                      max_events=max(int(r['events']) for r in cohort),
                      bpf_loads=0, bpf_executions=0, guest=label, separate_step_function=separate,
                      raw=(raw / label).as_posix())
        summaries.append(result)
        command = json.loads(read(raw / f'{label}-command.json.gz'))
        args = command['argv']
        guests.append(dict(guest=label, image=args[args.index('-kernel') + 1], image_sha256=command['image_sha256'],
                           vcpus=args[args.index('-smp') + 1],
                           version=read(raw / label / 'version.gz').strip(),
                           raw=(raw / f'{label}-serial.log.gz').as_posix()))
    write('cases.csv', rows)
    if len(labels) == 2:
        def fingerprint(label):
            return {(r['kind'], r['quantum'], r['hold']):
                    {k: v for k, v in r.items() if k not in ['guest', 'cpu', 'separate_step_function']}
                    for r in rows if r['guest'] == label}
        assert fingerprint('native') == fingerprint('separate')
    write('shapes.csv', shapes)
    write('summary.csv', summaries)
    write('guest.csv', guests)
    print(len(rows), 'native cases, no mismatches; first pending then true per guest:',
          [r['cap_false_negatives'] for r in summaries])
    print('CSV bytes:', sum((HERE / n).stat().st_size for n in ['cases.csv', 'shapes.csv', 'summary.csv', 'guest.csv']))


if __name__ == '__main__':
    main()
