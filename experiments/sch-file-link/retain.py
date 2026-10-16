#!/usr/bin/env python3
"""Retain emitted link artifacts and compact replay inputs before build cleanup."""
import argparse
import csv
import gzip
import json
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def read_json(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['run', 'build', 'baseline']:
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args()
    baseline = read_json(a.baseline)
    with gzip.open(a.run / 'kvm/compiled/linked.csv.gz', 'rt') as f:
        linked = {r['function'] for r in csv.DictReader(f)}
    old = {r['function'] for r in baseline}
    prepared = read_json(a.build / 'prepared/functions.json')
    added = []
    for row in prepared:
        if row['status'] != 'emitted' or row['function'] not in linked - old:
            continue
        row = dict(row)
        folder = a.run / 'artifacts' / row['function']
        folder.mkdir(parents=True, exist_ok=True)
        source = Path(row['object']).with_name('component-final.bc')
        shutil.copyfile(source, folder / source.name)
        for key in ['object', 'fields']:
            source = Path(row[key])
            target = folder / source.name
            shutil.copyfile(source, target)
            row[key] = str(target.resolve())
        added.append(row)
    # A publication failure never silently drops an already linked root.
    assert old <= linked and {r['function'] for r in added} == linked - old
    (a.run / 'current-functions.json.gz').write_bytes(
        gzip.compress(json.dumps(baseline + added).encode(), mtime=0))
    with ZipFile(a.run / 'inputs.zip', 'w', compression=ZIP_DEFLATED, compresslevel=3) as z:
        z.write(a.build / 'manifest.json.gz', 'manifest.json.gz')
        for source in sorted((a.build / 'inputs').glob('*.bc')):
            z.write(source, 'inputs/' + source.name)
        for row in prepared:
            if row['status'] != 'emitted':
                continue
            source = Path(row['object'])
            for name in ['component.o', 'component-final.bc', 'fields.tsv']:
                z.write(source.with_name(name), 'emitted/' + row['function'] + '/' + name)
    print(json.dumps(dict(linked=len(linked), added=len(added),
                          retained_input_bytes=(a.run / 'inputs.zip').stat().st_size)))


if __name__ == '__main__':
    main()
