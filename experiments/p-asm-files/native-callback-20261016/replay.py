#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Replay fixed outside-module callbacks on the consumer's coherent native IR."""
import argparse
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(__doc__)
for name in ('inventory-tool', 'export-tool', 'source', 'native', 'image',
             'catalog', 'compiler-def', 'members', 'out'):
    p.add_argument('--' + name, type=Path, required=True)
a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
requests = a.out / 'requests'
inventory = subprocess.check_output([a.inventory_tool, a.source, a.image,
                                     a.catalog, a.members, requests])
(a.out / 'inventory.json').write_bytes(inventory)
native = a.out / 'native.bc'; fragment = a.out / 'callback.def'
report = subprocess.check_output([a.export_tool, a.native, a.image, a.catalog,
                                  requests, native, fragment])
(a.out / 'exports.json').write_bytes(report)
if json.loads(report)['exported'] != json.loads(inventory)['requests']:
    raise SystemExit('callback export refused; retain current catalogs and inspect exports.json')
for name, original in [('registration.def', a.catalog), ('compiler.def', a.compiler_def)]:
    (a.out / name).write_bytes(original.read_bytes() + fragment.read_bytes())
print(native)
