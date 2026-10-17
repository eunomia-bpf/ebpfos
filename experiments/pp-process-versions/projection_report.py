#!/usr/bin/env python3
"""Extract BTF-generated owner paths and their scoped per-process KVM results."""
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
from integrated_image_report import sections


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
    path = json.loads(read(image, 'projection.json'))
    assert path['root'] == 'vm_area_desc' and path['argument'] == 0
    assert path['owner'] == 'policy_file' and path['owner_bytes'] == 120 and path['void_owner_bridge']
    assert path['target'] == 'vm_operations_struct' and path['target_bytes'] == 112
    assert [(s['record'], s['member'], s['byte_offset'], s['operation']) for s in path['steps']] == [
        ('vm_area_desc', 'file', 8, 'load pointer'), ('file', 'private_data', 24, 'load pointer'),
        ('policy_file', 'mapping_operations', 8, 'record address')]
    lowering = json.loads(read(image, 'constructor.json'))
    lowering.pop('publication', None)
    assert (lowering['source_instructions'], lowering['result_instructions'], lowering['projection_instructions'],
            lowering['source_blocks'], lowering['result_blocks'], lowering['replaced_stores']) == (22, 27, 5, 5, 5, 1)
    assert lowering['original_calls'] == ['touch_atime']
    lowering['original_calls'] = ';'.join(lowering['original_calls'])
    lowering.update({k: v for k, v in path.items() if k not in ['function', 'steps', 'discovery']})
    initial=Path('results/pp-projection-image-20261016-01')
    lowering['valid_object_identical_after_pointer_depth_repair']=int(
        gzip.decompress((initial/'constructor.o.gz').read_bytes()) == gzip.decompress((image/'constructor.o.gz').read_bytes()))
    assert lowering['valid_object_identical_after_pointer_depth_repair']
    calls = []
    with tempfile.TemporaryDirectory(prefix='pp-projection-report-') as temporary:
        paths = []
        for label, root in [('before', Path(inputs['baseline_image_run'])), ('after', image)]:
            obj = Path(temporary)/(label+'.o')
            obj.write_bytes(gzip.decompress((root/'constructor.o.gz').read_bytes()))
            paths.append(obj)
        before, after = [sections(obj)['.text'][1] for obj in paths]
        lowering.update(native_text_before_bytes=len(before), native_text_after_bytes=len(after),
                        native_text_identical=int(before == after), handwritten_projection_compiled=0)
        command = json.loads(read(image, 'constructor-projection-build.log').splitlines()[0])['argv']
        assert Path(command[0]).name == 'ops-projection'
        for line in subprocess.check_output(['llvm-objdump-18', '-dr', str(paths[1])], text=True).splitlines():
            if 'R_X86_64_PLT32' in line:
                calls.append(dict(stage='native constructor; outside policy timer',
                                  target=line.split()[-1].removesuffix('-0x4'), call_relocations=1))
        assert sorted(r['target'] for r in calls) == ['__fentry__', 'touch_atime']
        native = Path(temporary)/'vmlinux'
        native.write_bytes(gzip.decompress((image/'vmlinux.gz').read_bytes()))
        symbols = {line.split()[-1] for line in subprocess.check_output(['llvm-nm-18', str(native)], text=True).splitlines() if line.split()}
        assert 'pp_owned_mmap_prepare' in symbols and 'pp_factory_operations' not in symbols and 'policy_file_prepare' not in symbols
    for name, records in [('projection-path', path['steps']), ('projection-lowering', [lowering]), ('constructor-calls', calls)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
    shutil.copyfile(a.host_run/'controls.csv', a.out/'projection-controls.csv')
    old=json.loads(read(Path('results/pp-projection-root-20261016-01'), 'commands.json'))
    fixed=json.loads(read(a.host_run, 'commands.json'))
    repair=[]
    for version, commands, label, expected in [('initial', old, 'old-acceptance', 0),
                                               ('fixed', fixed, 'double-pointer-root', 1)]:
        command=next(r for r in commands if r['label']==label)
        assert command['rc']==expected
        repair.append(dict(compiler=version, case='pointer-to-pointer root', rc=command['rc'], accepted=int(command['rc']==0)))
    with (a.out/'projection-origin-repair.csv').open('w', newline='') as stream:
        writer=csv.DictWriter(stream, fieldnames=list(repair[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(repair)
    for path in a.out.glob('*.csv'):
        assert path.stat().st_size <= 1000000


if __name__ == '__main__':
    main()
