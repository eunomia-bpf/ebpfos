#!/usr/bin/env python3
"""Extract cold export resolution, unchanged bodies and process/fork results."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from file_report import read, rows
from integrated_image_report import sections


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['run', 'before', 'after', 'prepare', 'image-run', 'rt-image', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    here = Path(__file__).resolve().parent
    subprocess.run([sys.executable, str(here/'fork_report.py'), '--run', str(a.run),
                    '--out', str(a.out), '--rebased'], check=True)
    subprocess.run([sys.executable, str(here/'integrated_image_report.py'), '--image-run', str(a.image_run),
                    '--rt-image', str(a.rt_image), '--rebase-run', str(a.run), '--out', str(a.out)], check=True)
    controls, summaries = [], []
    for stage, directory, label in [('before', a.before, 'legacy'), ('after', a.after, 'resolved')]:
        root = directory/label
        assert read(root, 'control.rc').strip() == '0'
        records = rows(root, 'exports.csv')
        assert next(r for r in records if r[0] == 'export-control-summary')[1:] == [label, '20', '0']
        selected = [r for r in records if r[0] == 'export-control']
        assert len(selected) == 20
        refused = kept_calls = 0
        for case in ['policy-first', 'policy-last', 'missing-policy', 'duplicate-policy']:
            for operation in ['file-bind', 'mm-rebind', 'object-create', 'device-mmap', 'measure']:
                r, = [r for r in selected if r[1:3] == [case, operation]]
                expected = 91 if stage == 'before' and case in ['policy-last', 'missing-policy'] else (
                    2 if stage == 'after' and case == 'missing-policy' else
                    76 if stage == 'after' and case == 'duplicate-policy' else 0)
                decision = int(not expected and operation != 'measure')
                old_sum = 0 if not expected and operation == 'mm-rebind' else -22528
                assert list(map(int, r[3:])) == [expected, expected, decision, 0, 1024, old_sum, 1]
                if expected:
                    refused += 1
                    kept_calls += 1024
                controls.append(dict(stage=stage, case=case, operation=operation, result=-expected,
                                     actual_split_request=decision, old_mapping_calls=1024,
                                     old_mapping_sum=old_sum, passed=1))
        loaded = next(r for r in records if r[0] == 'export-loaded')
        assert list(map(int, loaded[2:4])) == [14, 2]
        summaries.append(dict(stage=stage, controls=20, refused=refused, preserved_calls_after_refusal=kept_calls,
                              shared_export_verified_instructions=14, shared_export_functions=2, errors=0))
    records = rows(a.run/'compiled', 'aligned.csv')
    loaded = next(r for r in records if r[0] == 'export-loaded')
    assert list(map(int, loaded[2:4])) == [14, 2]
    tables = []
    for version in range(3):
        r, = [r for r in records if r[:2] == ['export-table', str(version)]]
        assert list(map(int, r[2:4])) == [2, 0 if version == 1 else 1]
        assert r[5] == loaded[4] and r[6] == loaded[1] and r[4] != r[5]
        tables.append(dict(version=version, exports=2, memory_policy_slot=int(r[3]), memory_native_id=int(r[4]),
                           shared_native_id=int(r[5]), shared_program_id=int(r[6])))
    lifetime = []
    for stage in ['m', 'k']:
        r, = [r for r in records if r[:3] == ['export-lifetime', loaded[1], stage]]
        expected = int(stage == 'm')
        assert r[3:] == [str(expected), '1']
        lifetime.append(dict(stage=stage, shared_program_id=int(loaded[1]), present=expected, passed=1))
    bodies = []
    inputs = json.loads(read(a.run, 'exports-inputs.json'))
    with tempfile.TemporaryDirectory(prefix='pp-export-body-') as tmp:
        for name, previous, packed in [
                ('to_ratio', Path(inputs['baseline_run'])/'artifacts/to_ratio/component.o', a.prepare/'shared-export.o.gz'),
                ('special_mapping_split', Path('results/pp-process-versions-20261016-13/deny.o.gz'), a.prepare/'split.o.gz')]:
            old = Path(tmp)/'before.o'
            old.write_bytes(gzip.decompress(previous.read_bytes()) if previous.suffix == '.gz' else previous.read_bytes())
            new = Path(tmp)/'after.o'
            new.write_bytes(gzip.decompress(packed.read_bytes()))
            left, right = sections(old)['.text'][1], sections(new)['.text'][1]
            assert left == right
            bodies.append(dict(function=name, original_bytes=len(left), packaged_bytes=len(right),
                               executable_body_identical=1, supplied_source_body=0))
    for name, data in [('export-controls', controls), ('export-control-outcomes', summaries), ('export-tables', tables),
                       ('export-lifetime', lifetime), ('source-bodies', bodies)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
