#!/usr/bin/env python3
"""Expose existing census metadata for the C++ batch; never copy canonical IR."""
import argparse
import csv
import json
import subprocess
import shlex
from pathlib import Path
import tarfile
import hashlib
import os
from image_input import read_original_elf

ROOT=Path(__file__).resolve().parents[2]
CATALOG_CSV=Path(__file__).with_name('canonical-catalog.csv')


def read_census(archive_path, member, catalog_csv):
    if Path(archive_path).is_file():
        with tarfile.open(archive_path) as archive:
            return json.load(archive.extractfile(member))
    with Path(catalog_csv).open() as stream:
        return {'functions':[dict(json.loads(row['catalog_fields_json']),
                                  function=row['function']) for row in csv.DictReader(stream)]}


def restore_source_objects(archive_path, store):
    archive_path = Path(archive_path)
    prefix = archive_path.name.removesuffix('.tar.gz')+'/source-objects/'
    objects = {}
    with tarfile.open(archive_path) as archive:
        for member in archive:
            if not member.isfile() or not member.name.startswith(prefix) or not member.name.endswith('.o'):
                continue
            relative = Path(member.name[len(prefix):])
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('source object outside output directory')
            objects[relative] = archive.extractfile(member).read()
    if not objects:
        raise ValueError(f'source-object archive contains no source-objects/*.o: {archive_path}')
    identity = hashlib.sha256()
    for relative, data in sorted(objects.items()):
        identity.update(relative.as_posix().encode()+b'\0')
        identity.update(hashlib.sha256(data).digest())
    folder = Path(store)/identity.hexdigest()
    for relative, data in objects.items():
        target = folder/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        # Other compiler preparations can read this same immutable input set.
        # Publish replacements atomically, preserving an already open reader.
        temporary = target.with_name(target.name+f'.{os.getpid()}.tmp')
        try:
            temporary.write_bytes(data)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return folder, len(objects)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=Path('results/p-asm-attribution-20261007.tar.gz'))
    parser.add_argument('--member', default='p-asm-attribution-20261007/census-with-module.json')
    parser.add_argument('--catalog-csv', type=Path, default=CATALOG_CSV,
                        help='durable census fields used when the historical archive is absent; original ELF/object checks still run')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--native-linker-map', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f/linker.map'))
    parser.add_argument('--object-build', type=Path, help='recheck assembly candidates in this rebuilt kernel output')
    parser.add_argument('--rebind-tool', type=Path, help='reuse this C++ rebind-objects executable; required with --object-build')
    parser.add_argument('--previous-object-build', type=Path, default=Path('.build/u-endstate-kernel'))
    parser.add_argument('--source-object-archive', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f/assembly-source-objects.tar.gz'),
                        help='retained assembled inputs; only source-objects/*.o are restored')
    parser.add_argument('--image-archive', type=Path, default=ROOT/'results/p-asm-files-20261007.tar.gz')
    parser.add_argument('--image-member', default='p-asm-files-20261007/image.elf')
    parser.add_argument('--linked-only', action='store_true', help='skip automatic source-object restoration')
    args = parser.parse_args()
    if args.object_build and not args.rebind_tool:
        parser.error('--object-build requires --rebind-tool')
    if not args.object_build and not args.linked_only and not args.source_object_archive.is_file():
        parser.error(f'required source-object archive is missing: {args.source_object_archive}; '
                     'use --linked-only only for a linked-image diagnostic')
    census = read_census(args.archive, args.member, args.catalog_csv)
    # Drop the repeated ancestor lists and census-only observations. Selection,
    # prototype binding, decoding and all translation remain in the C++ compiler.
    fields = ('function', 'size', 'address', 'closures_blocked', 'source_candidates',
              'ir_alias_source', 'module_asm_alias_target')
    rows = [{key: row[key] for key in fields if key in row} for row in census['functions']]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if not args.object_build and not args.linked_only:
        try:
            args.object_build,restored=restore_source_objects(args.source_object_archive,ROOT/'.build/asm-source-inputs')
        except ValueError as error:
            parser.error(str(error))
        print('restore source objects:',args.source_object_archive,'objects='+str(restored),flush=True)
        if args.rebind_tool is None:
            args.rebind_tool=args.out.parent/'assembly-input-tools/rebind-objects'
            args.rebind_tool.parent.mkdir(parents=True,exist_ok=True)
            flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all','--system-libs'],text=True))
            command=['clang++-18',str(ROOT/'experiments/p-asm-files/rebind-objects.cpp'),*flags,'-std=c++17','-O2','-o',str(args.rebind_tool)]
            print(shlex.join(command),flush=True)
            subprocess.run(command,check=True)
    metadata = {'source_archive': str(args.archive), 'source_member': args.member,
                'linker_map': str(args.native_linker_map), 'functions': rows}
    if not args.archive.is_file(): metadata['source_catalog_csv'] = str(args.catalog_csv)
    args.out.write_text(json.dumps(metadata, indent=2) + '\n')
    if args.object_build:
        rebound=args.out.with_suffix('.rebound.json')
        image=read_original_elf(args.image_archive, args.image_member)
        subprocess.run([str(args.rebind_tool.resolve()),str(args.out.resolve()),'-',
                        str(args.previous_object_build.resolve()),str(args.object_build.resolve()),
                        str(rebound.resolve())],input=image,check=True)
        rebound.replace(args.out)


if __name__ == "__main__":
    main()
