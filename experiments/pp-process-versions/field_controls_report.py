#!/usr/bin/env python3
"""Read the accepted pointer contract and three actual KVM refusals."""
import argparse
import csv
from pathlib import Path
import re
from file_report import read, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    root = a.run/'controls'
    assert read(root, 'control.rc').strip() == '0'
    data = rows(root, 'field.csv')
    assert next(r for r in data if r[0] == 'field-controls')[1:] == ['4', '0']
    result = []
    for name in ['field', 'short-layout', 'forged-pointer', 'unchecked-null']:
        code = int(next(r for r in data if r[:2] == ['field-load', name])[2])
        log = read(root, name+'.verifier')
        processed = int(re.findall(r'processed (\d+) insns', log)[-1])
        members = [r for r in data if r[:2] == ['field-program', name]]
        if name in ['field', 'short-layout']:
            assert code == 0 and len(members) == 1 and members[0][4] == '2'
            published, error = map(int, next(r for r in data if r[:2] == ['field-publish', name])[2:])
            assert (published >= 0 and error == 0) if name == 'field' else (published == -1 and error == 91)
            # EPROTOTYPE is 91 in the x86 Linux UAPI used by this guest.
            stage = 'published' if name == 'field' else 'complete native layout refused'
        else:
            assert code < 0 and not members
            assert not any(r[:2] == ['field-publish', name] for r in data)
            published, error = '', ''
            if name == 'forged-pointer':
                assert 'typed pointer requires a pointer or literal NULL' in log
            else:
                assert 'invalid mem access' in log and 'or_null' in log
            stage = 'verifier refused'
        result.append(dict(case=name, load_result=code, processed_instructions=processed,
                           publish_descriptor=published, publish_errno=error, result=stage, passed=1))
    with (a.out/'field-controls.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result)


if __name__ == '__main__':
    main()
