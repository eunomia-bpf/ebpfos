#!/usr/bin/env python3
"""Recover only the frozen witnessed functions for the ordinary cold linker."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
IMAGE = Path('/workspaces/canonical/wk-live-20261017/runtime358/image/vmlinux')


def read(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def packed(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(gzip.compress(json.dumps(value, indent=2).encode(), mtime=0))


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--scope', type=Path, default=Path(__file__).parent/'scale-scope.csv')
    p.add_argument('--coverage', type=Path, help='restrict recovery to names without a matched price')
    p.add_argument('--exclude-manifest', type=Path, help='skip lowered sources already recovered by an earlier run')
    a = p.parse_args()
    a.work = a.work.resolve()
    a.out = a.out.resolve()
    scope = list(csv.DictReader(a.scope.open()))
    if a.coverage:
        unpriced = {r['function'] for r in csv.DictReader(a.coverage.open()) if r['input_matched'] == '0'}
        scope = [r for r in scope if r['function'] in unpriced]
    if a.exclude_manifest:
        previous = {r['function'] for r in read(a.exclude_manifest)}
        scope = [r for r in scope if r['function'] not in previous]
    names = {r['function'] for r in scope}
    available = {}
    feed = ROOT/'experiments/wk-whole-kernel/open-image/wk-open-image-20261019T033119Z'
    for table in sorted(feed.glob('rt-admitted-*.csv')):
        for r in csv.DictReader(table.open()):
            if r['function'] in names and Path(r['unit']).is_file() and Path(r['fields']).is_file():
                available[r['function']] = dict(unit=Path(r['unit']), fields=Path(r['fields']),
                    source_btf=IMAGE, origin=str(table.relative_to(ROOT)))
    old = ROOT/'results/sch-cpu-helper-joins-20261016-04/current-functions.json.gz'
    for r in read(old):
        unit = Path(r['object']).with_name('component-final.bc')
        if r['function'] in names and r['function'] not in available and unit.is_file() and Path(r['fields']).is_file():
            available[r['function']] = dict(unit=unit, fields=Path(r['fields']),
                source_btf=ROOT/'results/sch-native-link-20261016-01/execution-image/vmlinux',
                origin=str(old.relative_to(ROOT)))
    units = a.work/'retained-units'
    units.mkdir(parents=True, exist_ok=True)
    retained, missing, inventory = [], [], []
    for r in scope:
        name = r['function']
        if name not in available:
            missing.append(r)
            inventory.append(dict(function=name, status='needs-source-compilation', source=''))
            continue
        entry = available[name]
        data = entry['unit'].read_bytes()
        if entry['unit'].suffix == '.gz':
            data = gzip.decompress(data)
        target = units/(r['id']+'.bc')
        target.write_bytes(data)
        retained.append(dict(id=r['id'], function=name, module=r['module'], status='retained',
            ir_sha256=hashlib.sha256(data).hexdigest(), source=str(entry['unit']),
            source_btf=str(entry['source_btf']), source_authority=str(entry['fields'].resolve())))
        inventory.append(dict(function=name, status='retained-lowered-source', source=entry['origin']))
    packed(a.out/'retained-manifest.json.gz', retained)
    packed(a.out/'missing-source-scope.json.gz', missing)
    packed(a.out/'input-availability.json.gz', inventory)
    print(json.dumps(dict(selected=len(scope), retained=len(retained), needs_compilation=len(missing))))


if __name__ == '__main__':
    main()
