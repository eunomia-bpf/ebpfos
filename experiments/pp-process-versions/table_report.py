#!/usr/bin/env python3
"""Join generated typed binding facts with ordinary file/VMA KVM execution."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
from file_report import read, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['run', 'plan-run', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('factory_report.py')),
                    '--run', str(a.run), '--out', str(a.out), '--skip-initcalls'], check=True)
    inputs = json.loads(read(a.run, 'factory-inputs.json'))
    image = Path(inputs['image_run'])
    bindings = json.loads(gzip.decompress((image/'operations_bindings.json.gz').read_bytes()))
    assert len(bindings) in [1,2]
    binding = bindings[0]
    assert binding['record'] == 'vm_operations_struct' and binding['record_bytes'] == 112
    assert binding['member'] == 'may_split' and binding['byte_offset'] == 24 and binding['pointer_bytes'] == 8
    assert binding['native_function'] == 'special_mapping_split'
    slots=len(bindings);preserved=112-8*slots
    if slots==2:
        second=bindings[1]
        assert (second['record'],second['record_bytes'],second['member'],second['byte_offset'],second['pointer_bytes'],second['native_function'])==(
            'vm_operations_struct',112,'mremap',32,8,'special_mapping_mremap')
    native_id = binding['native_btf_id']
    facts = []
    for arm in ['native', 'compiled']:
        tables = [r for r in rows(a.run/arm, 'aligned.csv') if r[0] == 'factory-table']
        assert len(tables) == 8
        for group in range(2):
            selected = [r for r in tables if r[1] == str(group)]
            assert len(selected) == 4 and [int(r[2]) for r in selected] == [0, 1, 1, 2]
            assert [int(r[3]) for r in selected] == [group+1, group+1, 2-group, group+1]
            for family, row in enumerate(selected):
                assert list(map(int, row[4:])) == [112, slots, preserved, 1]
                facts.append(dict(arm=arm, group=group, family=family, phase=row[2], version=row[3],
                                  native_btf_id=native_id, table_bytes=112, bound_slots=slots,
                                  unchanged_bytes=preserved, unchanged_bytes_match_original=1))
    for name, records in [('bindings', bindings), ('table-preservation', facts)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
    shutil.copyfile(a.plan_run/'controls.csv', a.out/'compiler-controls.csv')
    real_plans = json.loads(read(a.plan_run, 'real-plans.json'))
    plans = []
    for plan in real_plans:
        assert plan['rc'] == 0
        entries = json.loads(read(a.plan_run, 'real-'+plan['case']+'.json'))
        for entry in entries:
            plans.append(dict(case=plan['case'], stage='host plan only', **entry))
    with (a.out/'compiler-real-plans.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(plans[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(plans)
    for path in a.out.glob('*.csv'):
        assert path.stat().st_size <= 1000000


if __name__ == '__main__':
    main()
