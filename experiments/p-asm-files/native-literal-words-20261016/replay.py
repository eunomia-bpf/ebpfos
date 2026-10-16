#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Replay the whole registered fixed-format class on the consumer's native IR."""
import argparse
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(__doc__)
for name in ('inventory-tool', 'word-tool', 'native', 'catalog', 'compiler-def', 'out'):
    p.add_argument('--' + name, type=Path, required=True)
a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
profiles = a.out / 'profiles.json'
subprocess.run([a.inventory_tool, a.native, a.catalog, profiles], check=True)
rows = json.loads(profiles.read_text())
if any(row['reason'] for row in rows):
    raise SystemExit('registered format inventory refused; inspect profiles.json')
source = a.native; fragments = []
for index, name in enumerate(sorted({row['original'] for row in rows})):
    output = a.out / f'native-{index}.bc'; fragment = a.out / f'literal-{index}.def'
    subprocess.run([a.word_tool, 'export-literal', source, '__ebpfos_direct_varargs_' + name,
                    name, profiles, output, fragment, a.out / f'literal-{index}.json'], check=True)
    exported = json.loads((a.out / f'literal-{index}.json').read_text())
    expected = {(row['profile'], row['format']) for row in rows if row['original'] == name}
    if {(row['profile'], row['format']) for row in exported} != expected:
        raise SystemExit('not every requested format exported; retain the guarded catalog')
    source = output; fragments.append(fragment)
# Append to the complete consumer catalogs; preserve every old registration.
fragment = b''.join(path.read_bytes() for path in fragments)
(a.out / 'literal.def').write_bytes(fragment)
(a.out / 'registration.def').write_bytes(a.catalog.read_bytes() + fragment)
(a.out / 'compiler.def').write_bytes(a.compiler_def.read_bytes() + fragment)
print(source)
