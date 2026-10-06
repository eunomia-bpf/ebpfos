#!/usr/bin/env python3
"""Retain completed unified inputs and exact objects across producer cleanup."""
import argparse
from contextlib import ExitStack
import csv
import io
import json
import os
from pathlib import Path
import shutil
import tarfile


def freeze(producer, out, objects, archive_objects=False):
    out.mkdir(parents=True, exist_ok=True)
    objects.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        archives = {}

        def archive(path):
            if path not in archives:
                archives[path] = stack.enter_context(tarfile.open(path, 'r:gz'))
            return archives[path]

        def read(name):
            try:
                return (producer / name).read_bytes()
            except FileNotFoundError:
                saved = archive(producer.with_suffix('.tar.gz'))
                return saved.extractfile(saved.getmember(producer.name + '/' + name)).read()

        summary = json.loads(read('round-summary.json'))
        config = json.loads(read('compiler-config.json'))
        for name in ('round-summary.json', 'compiler-config.json', 'build.tsv',
                     'stock-loads.tsv', 'guest.log', 'guest-wire.log',
                     'load-summary.json', 'kernel-image.sha256', 'qemu-exit.txt',
                     'guest-command.json', 'composed/guest.log',
                     'composed/guest-wire.log', 'composed/load-summary.json',
                     'composed/kernel-image.sha256', 'composed/qemu-exit.txt',
                     'composed/guest-command.json'):
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(read(name))
        manifest_path = Path(config['canonical_manifest'])
        manifest = json.loads(manifest_path.read_text())
        shutil.copyfile(manifest_path.parent / manifest['functions'], out / 'cohort.tsv')
        manifest['functions'] = 'cohort.tsv'
        (out / 'canonical.json').write_text(json.dumps(manifest, indent=2) + '\n')
        compiler = Path(config['entry_plugin']).parent
        shutil.copyfile(compiler / 'revision.txt', out / 'compiler-revision.txt')
        rows = list(csv.DictReader(io.StringIO(read('build.tsv').decode()), delimiter='\t'))
        emitted = [row for row in rows if row['stage'] == 'built']
        # Composition reads the C++ entry's role from this report. Keep it
        # with the object so producer cleanup cannot prevent a cold replay.
        for row in emitted:
            name = row['id'] + '-program-entry.json'
            (out / name).write_bytes(read(name))
        if emitted:
            units = Path(emitted[0]['object']).parent.parent / 'units'
            for source, target in (('functions.tsv', 'cut-functions.tsv'),
                                   ('bindings.tsv', 'cut-bindings.tsv')):
                shutil.copyfile(units / source, out / target)
        missing = {}
        object_archive = None
        if emitted and archive_objects:
            source = Path(emitted[0]['object']).parent.with_suffix('.tar.gz')
            object_archive = objects.with_suffix('.tar.gz')
            temporary = object_archive.with_suffix('.gz.tmp')
            temporary.unlink(missing_ok=True)
            try:
                os.link(source, temporary)
            except OSError:
                shutil.copyfile(source, temporary)
            temporary.replace(object_archive)
        for row in ([] if archive_objects else emitted):
            source = Path(row['object'])
            target = objects / source.name
            try:
                with source.open('rb') as stream, target.open('wb') as output:
                    shutil.copyfileobj(stream, output)
            except FileNotFoundError:
                path = source.parent.with_suffix('.tar.gz')
                missing.setdefault(path, {})[source.name] = target
        # Gzip cannot seek cheaply: visit each archived object once in order,
        # rather than decompressing the archive again for every function.
        for path, wanted in missing.items():
            with tarfile.open(path, 'r|gz') as saved:
                for member in saved:
                    target = wanted.pop(Path(member.name).name, None) if member.isfile() else None
                    if target is not None:
                        with saved.extractfile(member) as stream, target.open('wb') as output:
                            shutil.copyfileobj(stream, output)
            if wanted:
                raise FileNotFoundError(f'{path}: missing objects {sorted(wanted)}')
        result = {'producer': str(producer), 'cohort': manifest['cohort'],
                  'roots': len(rows), 'objects': len(emitted),
                  'running': summary['running'],
                  'object_archive': str(object_archive) if object_archive else None,
                  'archives_read': sorted(str(path) for path in {*archives, *missing})}
        (out / 'snapshot.json').write_text(json.dumps(result, indent=2) + '\n')
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--producer', type=Path, required=True,
                        help='completed result directory, or basename of its .tar.gz archive')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--objects', type=Path, required=True)
    parser.add_argument('--archive-objects', action='store_true',
                        help='retain the producer\'s completed archive without expanding objects')
    args = parser.parse_args()
    print(json.dumps(freeze(args.producer, args.out, args.objects, args.archive_objects)))
