#!/usr/bin/env python3
"""Expose existing census metadata for the C++ batch; never copy canonical IR."""
import argparse
import json
import subprocess
import shlex
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--archive', type=Path, default=Path('results/p-asm-attribution-20261007.tar.gz'))
parser.add_argument('--member', default='p-asm-attribution-20261007/census-with-module.json')
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--native-linker-map', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f/linker.map'))
parser.add_argument('--object-build', type=Path, help='recheck assembly candidates in this rebuilt kernel output')
parser.add_argument('--rebind-tool', type=Path, help='C++ rebind-objects executable; required with --object-build')
parser.add_argument('--previous-object-build', type=Path, default=Path('.build/u-endstate-kernel'))
parser.add_argument('--source-object-archive', type=Path, default=ROOT/'results/p-string-ports-20261010.tar.gz',
                    help='retained assembled inputs; only source-objects/*.o are restored')
parser.add_argument('--image-archive', type=Path, default=ROOT/'results/p-asm-files-20261007.tar.gz')
parser.add_argument('--image-member', default='p-asm-files-20261007/image.elf')
parser.add_argument('--linked-only', action='store_true', help='skip automatic source-object restoration')
args = parser.parse_args()
if bool(args.object_build) != bool(args.rebind_tool):
    parser.error('--object-build and --rebind-tool are used together')
if not args.object_build and not args.linked_only and not args.source_object_archive.is_file():
    parser.error(f'required source-object archive is missing: {args.source_object_archive}; '
                 'use --linked-only only for a linked-image diagnostic')
with tarfile.open(args.archive) as archive:
    census = json.load(archive.extractfile(args.member))
# Drop the repeated ancestor lists and census-only observations. Selection,
# prototype binding, decoding and all translation remain in the C++ compiler.
fields = ('function', 'size', 'address', 'closures_blocked', 'source_candidates',
          'ir_alias_source', 'module_asm_alias_target')
rows = [{key: row[key] for key in fields if key in row} for row in census['functions']]
args.out.parent.mkdir(parents=True, exist_ok=True)
if not args.object_build and not args.linked_only:
    args.object_build=args.out.parent/'assembly-source-objects'
    prefix=args.source_object_archive.name.removesuffix('.tar.gz')+'/source-objects/'
    restored=0
    with tarfile.open(args.source_object_archive) as archive:
        for member in archive.getmembers():
            if not member.isfile() or not member.name.startswith(prefix) or not member.name.endswith('.o'):continue
            relative=Path(member.name[len(prefix):])
            if relative.is_absolute() or '..' in relative.parts:raise ValueError('source object outside output directory')
            target=args.object_build/relative;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(archive.extractfile(member).read());restored+=1
    if not restored:
        parser.error(f'source-object archive contains no source-objects/*.o: {args.source_object_archive}')
    args.rebind_tool=args.out.parent/'assembly-input-tools/rebind-objects'
    args.rebind_tool.parent.mkdir(parents=True,exist_ok=True)
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all','--system-libs'],text=True))
    command=['clang++-18',str(ROOT/'experiments/p-asm-files/rebind-objects.cpp'),*flags,'-std=c++17','-O2','-o',str(args.rebind_tool)]
    print('restore source objects:',args.source_object_archive,'objects='+str(restored),flush=True)
    print(shlex.join(command),flush=True)
    subprocess.run(command,check=True)
args.out.write_text(json.dumps({'source_archive': str(args.archive),
                               'source_member': args.member, 'linker_map': str(args.native_linker_map),
                               'functions': rows}, indent=2) + '\n')
if args.object_build:
    rebound=args.out.with_suffix('.rebound.json')
    with tarfile.open(args.image_archive) as archive:
        image=archive.extractfile(args.image_member).read()
    subprocess.run([str(args.rebind_tool.resolve()),str(args.out.resolve()),'-',
                    str(args.previous_object_build.resolve()),str(args.object_build.resolve()),
                    str(rebound.resolve())],input=image,check=True)
    rebound.replace(args.out)
