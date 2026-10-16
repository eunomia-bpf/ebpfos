#!/usr/bin/env python3
"""Extract cold argument-contract refusals and the unchanged process workload."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from file_report import read, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['run', 'contracts', 'host', 'image-run', 'rt-image', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('field_report.py')),
                    '--run', str(a.run), '--out', str(a.out)], check=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('integrated_image_report.py')),
                    '--image-run', str(a.image_run), '--rt-image', str(a.rt_image),
                    '--rebase-run', str(a.run), '--out', str(a.out)], check=True)
    root = a.contracts/'contracts'
    assert read(root, 'control.rc').strip() == '0'
    data = rows(root, 'arguments.csv')
    assert next(r for r in data if r[0] == 'argument-summary')[1:] == ['3', '6', '0']
    programs, refusals = [], []
    for name in ['field', 'maximum-zero', 'maximum-small', 'buffer-count']:
        r, = [r for r in data if r[:2] == ['argument-loaded', name]]
        assert r[3:] == [str(18 if name == 'field' else 8), '2']
        programs.append(dict(program=name, processed_instructions=r[3], functions=2,
                             natively_called=int(name == 'field')))
        if name == 'field':
            continue
        for width in [1, 2]:
            r, = [r for r in data if r[:3] == ['argument-refused', name, str(width)]]
            assert r[3:6] == ['-1', '91', '1024'] and int(r[6]) in [0, -22528] and r[7] == '1'
            refusals.append(dict(program=name, table_members=width, publication_result=-1,
                                 publication_errno=91, unchanged_policy_calls=1024, old_sum=r[6], passed=1))
    lines = read(a.host, 'iterator-host-tests.log').splitlines()
    assert json.loads(lines[0])['rc'] == 0
    assert lines[1] == 'host_case,accepted,expected' and lines[-1] == '23 host cases pass'
    host = list(csv.DictReader(io.StringIO('\n'.join(lines[1:-1]))))
    assert len(host) == 23 and all(r['accepted'] == r['expected'] for r in host)
    lines = read(a.host, 'iterator-selected272.log').splitlines()
    assert json.loads(lines[0])['rc'] == 8
    census = list(csv.DictReader(io.StringIO('\n'.join(lines[1:]))))
    assert len(census) == 272
    absent = {r['function']: r for r in census if r['argument_requirements_match'] == '0'}
    assert set(absent) == {'default_send_IPI_single_phys', 'native_send_call_func_single_ipi', 'native_smp_send_reschedule'}
    assert all(not r['native_tags'] and 'arg:max:' in r['compiled_tags'] for r in absent.values())
    for name, records in [('argument-programs', programs), ('argument-publications', refusals),
                           ('argument-host', host), ('argument-census', census)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
