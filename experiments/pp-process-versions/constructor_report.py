#!/usr/bin/env python3
"""Extract original-constructor lowering and its per-process KVM regression."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from file_report import read
def binary(root, name):
    return gzip.decompress((root/(name+'.gz')).read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['run', 'host-run', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('table_report.py')), '--run', str(a.run),
                    '--plan-run', 'results/pp-table-plan-20261016-01', '--out', str(a.out)], check=True)
    inputs = json.loads(read(a.run, 'factory-inputs.json'))
    image = Path(inputs['image_run'])
    lowering = json.loads(read(image, 'constructor.json'))
    assert lowering['source'] == 'generic_file_mmap_prepare' and lowering['output'] == 'pp_owned_mmap_prepare'
    assert lowering['source_instructions'] == 22 and lowering['result_instructions'] == 27
    assert lowering['projection_instructions'] == 5 and lowering['replaced_stores'] == 1
    assert lowering['source_blocks'] == lowering['result_blocks'] == 5
    assert lowering['original_calls'] == ['touch_atime']
    lowering['original_calls'] = ';'.join(lowering['original_calls'])
    before = Path('results/pp-constructor-image-20261016-02')
    lowering['valid_object_identical_after_origin_repair'] = int(binary(before, 'constructor.o') == binary(image, 'constructor.o'))
    assert lowering['valid_object_identical_after_origin_repair']
    machine = []
    with tempfile.TemporaryDirectory(prefix='pp-constructor-report-') as temporary:
        obj, native = Path(temporary)/'constructor.o', Path(temporary)/'vmlinux'
        obj.write_bytes(binary(image, 'constructor.o'))
        native.write_bytes(binary(image, 'vmlinux'))
        command = ['llvm-objdump-18', '-dr', str(obj)]
        dump = subprocess.check_output(command, text=True)
        symbols = {line.split()[-1] for line in subprocess.check_output(['llvm-nm-18', str(native)], text=True).splitlines() if line.split()}
        assert 'pp_owned_mmap_prepare' in symbols and 'pp_factory_operations' not in symbols and 'policy_file_prepare' not in symbols
        for line in dump.splitlines():
            if 'R_X86_64_PLT32' in line:
                target = line.split()[-1].removesuffix('-0x4')
                machine.append(dict(stage='constructor native code; outside policy timer', target=target, call_relocations=1))
        assert sorted(r['target'] for r in machine) == ['__fentry__', 'touch_atime']
    for name, records in [('constructor-lowering', [lowering]), ('constructor-calls', machine)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
    shutil.copyfile(a.host_run/'controls.csv', a.out/'constructor-controls.csv')
    for path in a.out.glob('*.csv'):
        assert path.stat().st_size <= 1000000


if __name__ == '__main__':
    main()
