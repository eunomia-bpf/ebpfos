#!/usr/bin/env python3
"""Expose existing census metadata for the C++ batch; never copy canonical IR."""
import argparse
import json
from pathlib import Path
import tarfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--archive', type=Path, default=Path('results/p-asm-attribution-20261007.tar.gz'))
parser.add_argument('--member', default='p-asm-attribution-20261007/census-with-module.json')
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--native-linker-map', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f/linker.map'))
args = parser.parse_args()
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
