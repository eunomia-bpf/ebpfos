#!/usr/bin/env python3
"""Replay one WK function, replacing only its scalar-packet compiler pass."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('wk-run', 'wk-build', 'plugin', 'build', 'out', 'function'):
        parser.add_argument('--' + name, required=True,
                            type=str if name == 'function' else Path)
    parser.add_argument('--cache', type=Path, default=Path('results/wk-cache'))
    parser.add_argument('--canonical', type=Path,
                        default=Path('/workspaces/canonical/20261006-2d3e88d9f'))
    args = parser.parse_args()
    args.build.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    identity = json.load(gzip.open(args.wk_run / 'identity.json.gz', 'rt'))
    row = next(json.loads(line) for line in gzip.open(
        args.wk_run / 'compilation-only.jsonl.gz', 'rt')
        if json.loads(line)['function'] == args.function)
    source_hash = row['input_ir_hash']
    source = args.build / 'source.bc'
    source.write_bytes(gzip.decompress((args.cache / 'blobs' / source_hash[:2] /
                                       (source_hash + '.gz')).read_bytes()))
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(args.canonical / 'vmlinux.btf'),
               EBPFOS_STATIC_CALL_BTF=str(args.canonical / 'vmlinux.btf'),
               P_X86_TABLE=str(args.canonical / 'p-source-table.tsv'),
               EBPFOS_ASM_FILES_FEATURES=str(args.canonical / 'feature-bits.tsv'))
    commands = []
    plugins = {}

    def command(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, env=env)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (args.out / (label + '.log')).write_bytes(result.stdout + result.stderr)
        return result.returncode

    current = source
    fixed_input = None
    for stage, names, passes in identity['lowering_stages']:
        if stage == 'types':
            fixed_input = current
        output = args.build / (stage + '.bc')
        paths = [args.wk_build / (name + '.so') for name in names]
        for path in paths:
            plugins[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        rc = command(stage, ['opt-18', *['-load-pass-plugin=' + str(p) for p in paths],
                             '-passes=' + passes, current, '-o', output])
        if rc:
            raise RuntimeError(stage + ' failed; see saved log')
        current = output
    before = command('baseline-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                                         '-filetype=obj', current, '-o', args.build / 'baseline.o'])
    stage, names, passes = next(s for s in identity['lowering_stages'] if s[0] == 'types')
    paths = [args.plugin if name == 'arg-packets' else args.wk_build / (name + '.so')
             for name in names]
    fixed = args.build / 'fixed.types.bc'
    rc = command('fixed-types', ['opt-18', *['-load-pass-plugin=' + str(p) for p in paths],
                                 '-passes=' + passes, fixed_input, '-o', fixed])
    if rc:
        raise RuntimeError('fixed types failed; see saved log')
    # Repeat the same final assembly check; no bytecode repair or limit change.
    _, names, passes = identity['lowering_stages'][-1]
    checked = args.build / 'fixed.checked.bc'
    rc = command('fixed-assembly-check', ['opt-18', *[
        '-load-pass-plugin=' + str(args.wk_build / (name + '.so')) for name in names],
        '-passes=' + passes, fixed, '-o', checked])
    if rc:
        raise RuntimeError('fixed assembly check failed; see saved log')
    after = command('fixed-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                                     '-filetype=obj', checked, '-o', args.build / 'fixed.o'])
    result = dict(function=args.function, source_hash=source_hash,
                  baseline_rc=before, fixed_rc=after, frozen_plugins=plugins,
                  replacement_sha256=hashlib.sha256(args.plugin.read_bytes()).hexdigest(),
                  wk_admission_delta=None, source_body_execution=False)
    (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    (args.out / 'replay.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return after


if __name__ == '__main__':
    raise SystemExit(main())
