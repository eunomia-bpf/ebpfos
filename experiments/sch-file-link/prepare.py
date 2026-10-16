#!/usr/bin/env python3
"""Prepare one scheduler source file through the existing on-demand linker."""
import argparse
import csv
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile


def typed_input(raw, index, function):
    source = raw / 'units' / (str(index) + '.bc.gz')
    if source.is_file():
        return gzip.decompress(source.read_bytes()), 'units'
    # WK retires generated unit directories after retaining these same-run
    # compiler products. Read that archive; never borrow a different run.
    for name in ['module-sources.zip', 'admitted-sources.zip']:
        source = raw / name
        if not source.is_file():
            continue
        with ZipFile(source) as archive:
            rows = json.loads(archive.read('manifest.json'))
            row = next((r for r in rows if r['function'] == function and r['id'] == index
                        and r['status'] == 'retained'), None)
            if row:
                return gzip.decompress(archive.read(row['member'])), name
    return None, 'missing same-run typed input'


def source_files(members, inventory):
    """Included .c files retain their identity; header bodies belong to their TU."""
    originals = {r['function']: r for r in inventory}
    result = {}
    for row in members:
        if row['module'] != 'kernel/sched':
            continue
        name = row['function']
        source = originals[name]['source'].removeprefix('kernel-src/')
        result[name] = source if source.startswith('kernel/sched/') and source.endswith('.c') else row['unit']
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['members', 'inventory', 'checkpoint', 'raw', 'linked', 'work', 'out']:
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--source-file', required=True)
    p.add_argument('--source-btf', type=Path, help='producer image if its recorded build path has retired')
    a, linker_args = p.parse_known_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    with a.members.open() as f:
        members = list(csv.DictReader(f))
    with a.inventory.open() as f:
        files = source_files(members, csv.DictReader(f, delimiter='\t'))
    with a.linked.open() as f:
        linked = {r['function'] for r in csv.DictReader(f)
                  if r.get('linked', r.get('linked_in_place')) in ['1', 'True']}
    roots = json.loads(gzip.decompress(a.checkpoint.read_bytes()))['roots']
    selected = [r for r in roots if files[r['function']] == a.source_file]
    if not selected:
        p.error('source file has no members in the configured scheduler')
    records, retained = [], []
    units = work / 'inputs'
    units.mkdir(exist_ok=True)
    for row in selected:
        name, index = row['function'], row['id']
        record = dict(function=name, id=index, source_file=files[name],
                      compiled=row['compiled'], already_linked=name in linked,
                      compiler_stage=row['compiler_stage'],
                      compiler_message=row['compiler_message'])
        if row['compiled'] and name not in linked:
            data, record['input_source'] = typed_input(a.raw, index, name)
            if data is not None:
                (units / (str(index) + '.bc')).write_bytes(data)
                retained.append(dict(function=name, id=index, module='kernel/sched',
                                     status='retained', ir_sha256=hashlib.sha256(data).hexdigest()))
        records.append(record)
    (out / 'source-members.json.gz').write_bytes(gzip.compress(json.dumps(records).encode(), mtime=0))
    manifest = work / 'manifest.json.gz'
    manifest.write_bytes(gzip.compress(json.dumps(retained).encode(), mtime=0))
    identity = json.loads(gzip.decompress((a.raw / 'identity.json.gz').read_bytes()))
    source_btf = a.source_btf or Path(identity['kernel_build']) / 'vmlinux'
    # Preserve the file's complete denominator, but do not rebuild bindings
    # already tested by RT or give rejected/uncompiled members placeholders.
    command = [sys.executable, str(Path(__file__).resolve().parents[1] / 'rt-live/ondemand_prepare.py'),
               '--manifest', str(manifest), '--units', str(units),
               '--source-btf', str(source_btf.resolve()),
               '--work', str(work / 'prepared'), '--out', str(out / 'prepared'), *linker_args]
    (out / 'command.json.gz').write_bytes(gzip.compress(json.dumps(command).encode(), mtime=0))
    subprocess.run(command, check=True)


if __name__ == '__main__':
    main()
