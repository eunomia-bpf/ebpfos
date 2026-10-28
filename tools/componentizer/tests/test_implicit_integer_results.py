#!/usr/bin/env python3
"""Check recovered hidden integer-result slots and numeric read observations."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'type-plugin', 'mutator', 'btf', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        import os
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True,
                                env={**os.environ, **(env or {})})
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, returncode=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        assert 'ignoring invalid debug info' not in result.stderr
        return result.stdout + result.stderr

    source = ROOT / 'experiments/v-verifier/implicit-result-control.c'
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source,
                   '-o', args.out / 'source.bc'])
    modes = ['valid', 'missing-nonnull', 'missing-result-binding',
             'local-input-binding', 'oversized-output', 'escaped-output']
    lower = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
             '-passes=ebpfos-source-return-types,verify']
    for mode in modes:
        original, fixed = [args.out / (mode + suffix) for suffix in ('.bc', '-fixed.bc')]
        run(mode + '-input', [args.mutator.resolve(), args.out / 'source.bc', original, mode])
        log = run(mode + '-lower', [*lower, original, '-o', fixed])
        assert ('integer_sret_abi implicit_result bytes=24' in log) == (mode == 'valid'), mode
        if mode == 'valid':
            run('executable-ir', ['llvm-diff-18', original, fixed])
            run('repeat', [*lower, fixed, '-o', args.out / 'repeat.bc'])
            first = run('first-ir', ['llvm-dis-18', fixed, '-o', '-']).splitlines()[1:]
            second = run('repeat-ir', ['llvm-dis-18', args.out / 'repeat.bc', '-o', '-']).splitlines()[1:]
            assert first == second
            assert 'arg:nonnull' in '\n'.join(first) and 'sret:bytes24' in '\n'.join(first)
    run('no-debug-input', ['opt-18', '-strip-debug', args.out / 'valid.bc',
                           '-o', args.out / 'no-debug.bc'])
    log = run('no-debug', [*lower, args.out / 'no-debug.bc', '-o', args.out / 'no-debug-fixed.bc'])
    assert 'integer_sret_abi implicit_result ' not in log
    modes.append('no-debug')
    log = run('read-profile', ['opt-18', '-mtriple=bpf',
        '-load-pass-plugin=' + str(args.type_plugin.resolve()),
        '-passes=ebpfos-btf-call-types,verify', args.out / 'valid-fixed.bc',
        '-o', args.out / 'read-profile.bc'], env={'EBPFOS_TYPE_BTF': str(args.btf.resolve())})
    # The read input and the syscall driver's scalar-only request record
    # both receive existing memory ABI annotations.
    assert json.loads(log.splitlines()[-1])['call_parameters'] >= 2
    described = run('read-profile-ir', ['llvm-dis-18', args.out / 'read-profile.bc', '-o', '-'])
    assert 'arg:untrusted' in described
    (args.out / 'summary.json').write_text(json.dumps(dict(
        recovered_result_bytes=24, controls=len(modes), executable_ir_unchanged=True,
        idempotent=True, read_profile_arguments=json.loads(log.splitlines()[-1])['call_parameters'], exclusions=modes[1:]), indent=2) + '\n')
    print((args.out / 'summary.json').read_text(), end='')
