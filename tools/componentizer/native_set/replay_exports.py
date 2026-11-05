# SPDX-License-Identifier: GPL-2.0-only
"""Replay complete export classes on a consumer's native IR and catalogs.

All IR and definition transformations run in the existing C++ generators.
The complete registration catalog remains distinct from source aliases.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from functools import partial
from tools.common import run_logged


def main(argv=None):
    parser = argparse.ArgumentParser(__doc__)
    for name in ('native', 'source', 'compiler-def', 'registration-def', 'out',
                 'field-tool', 'abi-tool', 'retained-tool', 'merge-tool',
                 'registry-tool', 'retained-requests'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=False)
    native, compiler, registry = args.native, args.compiler_def, args.registration_def
    steps = []

    def run(label, argv):
        process = subprocess.run(list(map(str, argv)), capture_output=True)
        (args.out / (label + '.stdout')).write_bytes(process.stdout)
        (args.out / (label + '.stderr')).write_bytes(process.stderr)
        steps.append(dict(label=label, argv=list(map(str, argv)), rc=process.returncode))
        (args.out / 'commands.json').write_text(json.dumps(steps, indent=2))
        process.check_returncode()
        return process.stdout
    run = partial(run_logged, commands=steps, log_first=True)

    for name, tool in [('fields', args.field_tool), ('abi', args.abi_tool),
                       ('retained', args.retained_tool)]:
        output = args.out / (name + '.bc')
        fragment = args.out / (name + '.def')
        if name == 'fields':
            argv = [tool, native, args.source, compiler, '--all', output, fragment]
        elif name == 'abi':
            argv = [tool, native, compiler, '--all', output, fragment]
        else:
            argv = [tool, native, args.retained_requests, output, fragment]
        run(argv, record=args.out / 'commands.json', label=name, stdout_log=args.out / (name + '.stdout'), stderr_log=args.out / (name + '.stderr')).stdout
        next_compiler = args.out / (name + '-compiler.def')
        next_registry = args.out / (name + '-registration.def')
        run([args.merge_tool, '--extend', compiler, next_compiler, fragment], record=args.out / 'commands.json', label=name + '-merge', stdout_log=args.out / (name + '-merge' + '.stdout'), stderr_log=args.out / (name + '-merge' + '.stderr')).stdout
        run([args.registry_tool, compiler, next_compiler, registry, next_registry], record=args.out / 'commands.json', label=name + '-registry', stdout_log=args.out / (name + '-registry' + '.stdout'), stderr_log=args.out / (name + '-registry' + '.stderr')).stdout
        native, compiler, registry = output, next_compiler, next_registry
    for source, name in [(native, 'native.bc'), (compiler, 'compiler.def'),
                         (registry, 'registration.def')]:
        source.rename(args.out / name)
    print(json.dumps(dict(native=str(args.out / 'native.bc'),
                          compiler=str(args.out / 'compiler.def'),
                          registry=str(args.out / 'registration.def'), steps=len(steps))))
