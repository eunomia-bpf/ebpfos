#!/usr/bin/env python3
"""Expose existing census metadata for the C++ batch; never copy canonical IR."""
import argparse
import json
import subprocess
from pathlib import Path
import tarfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--archive', type=Path, default=Path('results/p-asm-attribution-20261007.tar.gz'))
parser.add_argument('--member', default='p-asm-attribution-20261007/census-with-module.json')
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--native-linker-map', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f/linker.map'))
parser.add_argument('--object-build', type=Path, help='recheck assembly candidates in this rebuilt kernel output')
parser.add_argument('--rebind-tool', type=Path, help='C++ rebind-objects executable; required with --object-build')
parser.add_argument('--previous-object-build', type=Path, default=Path('.build/u-endstate-kernel'))
args = parser.parse_args()
if bool(args.object_build) != bool(args.rebind_tool):
    parser.error('--object-build and --rebind-tool are used together')
with tarfile.open(args.archive) as archive:
    census = json.load(archive.extractfile(args.member))
# Drop the repeated ancestor lists and census-only observations. Selection,
# prototype binding, decoding and all translation remain in the C++ compiler.
fields = ('function', 'size', 'address', 'closures_blocked', 'source_candidates',
          'ir_alias_source', 'module_asm_alias_target')
rows = [{key: row[key] for key in fields if key in row} for row in census['functions']]
args.out.parent.mkdir(parents=True, exist_ok=True)
args.out.write_text(json.dumps({'source_archive': str(args.archive),
                               'source_member': args.member, 'linker_map': str(args.native_linker_map),
                               'functions': rows}, indent=2) + '\n')
if args.object_build:
    rebound=args.out.with_suffix('.rebound.json')
    subprocess.run([str(args.rebind_tool.resolve()),str(args.out.resolve()),
                    str(args.native_linker_map.resolve().parent/'vmlinux'),
                    str(args.previous_object_build.resolve()),str(args.object_build.resolve()),
                    str(rebound.resolve())],check=True)
    rebound.replace(args.out)
