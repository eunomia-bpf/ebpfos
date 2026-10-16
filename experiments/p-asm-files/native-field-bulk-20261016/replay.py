#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Apply the complete scalar-load ABI class to coherent consumer inputs."""
import argparse
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(__doc__)
for name in ('tool', 'native', 'source', 'compiler-def', 'registration-def', 'out'):
    p.add_argument('--' + name, type=Path, required=True)
a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
fragment = a.out / 'scalar-loads.def'
result = subprocess.check_output([a.tool, a.native, a.source, a.compiler_def,
                                  '--all', a.out / 'native.bc', fragment])
(a.out / 'exports.json').write_bytes(result)
selected = {r['function'] for r in json.loads(result)['entries'] if r['status'] == 'exported'}

def source_name(line):
    line = line.strip()
    if not line.startswith(('NATIVE_FUNCTION(', 'NATIVE_INLINE_FUNCTION(',
                            'NATIVE_STATIC_CALL(', 'NATIVE_ALIAS(')):
        return None
    token = line.split('(', 1)[1].lstrip()
    if token.startswith('"'):
        return json.JSONDecoder().raw_decode(token)[0]
    return token.split(',', 1)[0].strip()

old = a.compiler_def.read_text().splitlines()
if not selected <= {source_name(line) for line in old}:
    raise SystemExit('exported source has no complete compiler mapping')
# These are registration records only; all executable transformation is C++.
(a.out / 'compiler.def').write_text('\n'.join(
    line for line in old if source_name(line) not in selected) + '\n' + fragment.read_text())
(a.out / 'registration.def').write_bytes(a.registration_def.read_bytes() + fragment.read_bytes())
print(a.out / 'native.bc')
