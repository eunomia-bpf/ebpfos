#!/usr/bin/env python3
"""Extract this scoped import repair without promoting root admission to closure."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

NAMES = {'sched_set_normal', 'sched_setattr', 'sched_setattr_nocheck'}
CAUSE = 'ownership: # must be referenced or trusted'


def write(path, rows):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert path.stat().st_size <= 1_000_000


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def attribute(text, name):
    own = f"('{name}') is safe for any args that match its prototype" in text
    validating = re.findall(r'^Validating (\S+)\(\) func#(\d+)\.\.\.', text, re.M)
    pcs = re.findall(r'^(\d+): \([0-9a-f]+\) ', text, re.M)
    processed = re.search(r'processed (\d+) insns \(limit (\d+)\)', text)
    assert own and validating and pcs and processed, name
    assert validating[-1][0] == '__sched_setscheduler', validating
    assert 'R1 must be referenced or trusted\n' in text
    assert int(processed[2]) == 1_000_000
    assert re.search(r'^' + pcs[-1] + r': .*call cap_capable#', text, re.M)
    return dict(root_own_body='admitted', stop_subprogram=validating[-1][0],
                subprogram=int(validating[-1][1]), instruction=int(pcs[-1]),
                processed=int(processed[1]), limit=int(processed[2]),
                cause=CAUSE, owner='U', blocking_native_callee='cap_capable')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    prepared = load(a.raw / 'prepare-replacement/functions.json.gz')
    assert {row['function'] for row in prepared} == NAMES
    assert all(row['status'] == 'emitted' for row in prepared)
    loads = []
    for name in sorted(NAMES):
        for copy in ['first', 'second']:
            path = a.raw / 'runtime-checked/compiled' / (name + '-' + copy + '.verifier.gz')
            loads.append(dict(function=name, copy=copy, **attribute(gzip.open(path, 'rt').read(), name),
                              raw=str(path)))
    write(a.out / 'runtime-loads.csv', loads)
    first = [row for row in loads if row['copy'] == 'first']
    write(a.out / 'runtime-refusals.csv', [dict(function=row['function'], cause=row['cause'],
          owner=row['owner'], instruction=row['instruction'], processed=row['processed'],
          stop_subprogram=row['stop_subprogram'], source_scope=str(a.raw / 'runtime-checked/compiled')) for row in first])
    write(a.out / 'per-function.csv', [dict(function=row['function'], compiled=1,
          own_body_admitted=1, complete_load_admitted=0, closure_complete=0,
          linked=0, **{k: row[k] for k in ['stop_subprogram', 'cause', 'instruction', 'processed']}) for row in first])
    subprograms = []
    for row in first:
        subprograms.extend([
            dict(caller=row['function'], body=row['function'], verdict='admitted', instruction='', cause=''),
            dict(caller=row['function'], body=row['stop_subprogram'], verdict='rejected',
                 instruction=row['instruction'], cause=row['cause'])])
    write(a.out / 'per-subprogram.csv', subprograms)
    write(a.out / 'classes.csv', [dict(cause=CAUSE, functions=3, owner='U'),
          dict(cause='assembly: inline asm', functions=0, owner='P'),
          dict(cause='codegen: unimplemented opcode', functions=0, owner='U'),
          dict(cause='dependency not compiled', functions=0, owner='P/U/V/SC')])
    write(a.out / 'blocking-callees.csv', [dict(callee='__sched_setscheduler', functions_blocked=3,
          body='real compiled global subprogram', stop_callee='cap_capable',
          cause=CAUSE, owner='U', native_boundary='cap_capable provided; argument contract rejected')])
    arms = []
    for arm in ['native', 'compiled']:
        row = load(a.raw / 'runtime-checked' / arm / 'summary.json.gz')
        assert row['linked_in_place'] == row['admitted'] == row['rolled_back'] == 0
        assert row['errors'] == (arm == 'compiled')
        arms.append(dict(arm=arm, **row))
    assert arms[1]['load_failures'] == 3
    assert not (a.raw / 'runtime-checked/failure').exists()
    write(a.out / 'arms.csv', arms)
    write(a.out / 'attempts.csv', [
        dict(attempt='runtime', stage='host import', KVM_launched=0, outcome='missing frozen kvm_guest.py'),
        dict(attempt='runtime-corrected', stage='host staging', KVM_launched=0, outcome='missing frozen workload.sh'),
        dict(attempt='runtime-checked/native', stage='KVM', KVM_launched=1, outcome='complete native oracle'),
        dict(attempt='runtime-checked/compiled', stage='KVM', KVM_launched=1, outcome='complete export; 3 load refusals; controller rc1'),
        dict(attempt='failure', stage='not launched', KVM_launched=0, outcome='no linked function after normal refusal')])
    print(json.dumps(dict(selected=3, compiled=3, own_body_admitted=3,
                          complete_load_admitted=0, closure_complete=0, linked=0,
                          load_attempts=len(loads), KVM_launched=2)))


if __name__ == '__main__':
    main()
