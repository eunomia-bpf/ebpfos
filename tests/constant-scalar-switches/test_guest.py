#!/usr/bin/env python3
"""Scoped scalar-mux differential; never a whole-image runner."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.common import run_logged
import sys
from tools import toolchain
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')


import pytest


@pytest.mark.guest
def test_guest(guest_arguments):
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'build', 'out', 'image'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(guest_arguments)
    build, out = args.build.resolve(), args.out.resolve()
    build.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (out / (label + '.log')).write_text(result.stdout + result.stderr)
        (out / 'control-commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout
    run = partial(run_logged, commands=commands, text=True, compress=False, newline='\n', log_first=True)

    # LLVM test input: full-width keys/results, two widths, duplicate-key
    # outer priority and arbitrary/default indices. No source or IR parsing.
    source = 'target triple = "bpf"\n'
    source += '@__mux_license = constant [4 x i8] c"GPL\\00", section "license"\n'
    source += 'define i32 @scalar_mux_control(ptr %ctx) section "syscall" {\n'
    source += ' %index = load i64, ptr %ctx, align 8\n'
    results = []
    for width, fallback in ((64, 0xfeed01234567abcd), (32, 0xbeef1923)):
        value = str(fallback)
        for n in range(33):
            key = n if n != 32 else 7  # The outer duplicate must win.
            answer = ((n+1) * 0x9e3779b97f4a7c15) & ((1 << width)-1)
            source += f' %c{width}_{n} = icmp eq i64 %index, {key}\n'
            source += f' %v{width}_{n} = select i1 %c{width}_{n}, i{width} {answer}, i{width} {value}\n'
            value = f'%v{width}_{n}'
        results.append(value)
    source += f' %wide = zext i32 {results[1]} to i64\n'
    source += f' %selected = xor i64 {results[0]}, %wide\n'
    level = [str((n * 0xd1342543de82ef95 + 0x123456789abcdef) & ((1 << 64)-1))
             for n in range(32)]
    for bit in range(5):
        source += f' %shift{bit} = lshr i64 %index, {bit}\n'
        source += f' %bit{bit} = and i64 %shift{bit}, 1\n'
        source += f' %mask{bit} = sub i64 0, %bit{bit}\n'
        next_level = []
        for n in range(0, len(level), 2):
            stem = f'tree{bit}_{n}'
            source += f' %{stem}_delta = xor i64 {level[n]}, {level[n+1]}\n'
            source += f' %{stem}_masked = and i64 %{stem}_delta, %mask{bit}\n'
            source += f' %{stem} = xor i64 {level[n]}, %{stem}_masked\n'
            next_level.append('%'+stem)
        level = next_level
    source += f' %result = xor i64 %selected, {level[0]}\n'
    source += ' %output = getelementptr i64, ptr %ctx, i64 1\n'
    source += ' store i64 %result, ptr %output, align 8\n ret i32 0\n}\n'
    (build / 'source.ll').write_text(source)
    run(['llvm-as-18', build / 'source.ll', '-o', build / 'source.bc'], out / ('control-assemble' + '.log'), record=out / 'control-commands.json', label='control-assemble').stdout
    opt = ['opt-18', '-load-pass-plugin='+str(args.plugin.resolve()),
           '-passes=function(ebpfos-constant-scalar-switches),verify']
    run([*opt, build / 'source.bc', '-o', build / 'fixed.bc'], out / ('control-lower' + '.log'), record=out / 'control-commands.json', label='control-lower').stdout
    repeat = run([*opt, build / 'fixed.bc', '-o', build / 'twice.bc'], out / ('control-idempotence' + '.log'), record=out / 'control-commands.json', label='control-idempotence').stdout
    assert not repeat and not (out/'control-idempotence.log').read_text()
    # The reader records the input filename in the module ID. Ignore only
    # that diagnostic comment when checking a repeated no-op pass.
    fixed_ir = run(['llvm-dis-18', build / 'fixed.bc', '-o', '-'], out / ('control-fixed-ir' + '.log'), record=out / 'control-commands.json', label='control-fixed-ir').stdout
    twice_ir = run(['llvm-dis-18', build / 'twice.bc', '-o', '-'], out / ('control-twice-ir' + '.log'), record=out / 'control-commands.json', label='control-twice-ir').stdout
    assert fixed_ir.splitlines()[1:] == twice_ir.splitlines()[1:]
    for variant in ('source', 'fixed'):
        run(['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', build / (variant + '.bc'), '-o', build / (variant + '.native.o')], out / ('control-' + variant + '-native-object' + '.log'), record=out / 'control-commands.json', label='control-' + variant + '-native-object').stdout
        run(['clang++-18', '-O2', '-static', toolchain.path('guest-tests-constant-scalar-switches-control-NATIVE.o'), build / (variant + '.native.o'), '-o', build / (variant + '.native')], out / ('control-' + variant + '-native-build' + '.log'), record=out / 'control-commands.json', label='control-' + variant + '-native-build').stdout
    original = run([build / 'source.native'], out / ('control-source-host' + '.log'), record=out / 'control-commands.json', label='control-source-host').stdout
    assert run([build / 'fixed.native'], out / ('control-fixed-host' + '.log'), record=out / 'control-commands.json', label='control-fixed-host').stdout == original
    run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', build / 'fixed.bc', '-o', build / 'control.o'], out / ('control-bpf-object' + '.log'), record=out / 'control-commands.json', label='control-bpf-object').stdout
    run(['clang++-18', '-O2', '-static', toolchain.path('guest-tests-constant-scalar-switches-control.o'), CANONICAL / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd', '-o', build / 'control'], out / ('control-loader' + '.log'), record=out / 'control-commands.json', label='control-loader').stdout
    spec = importlib.util.spec_from_file_location('transport', ROOT/
        'experiments/proto/archive/native-abi/koperation-instructions/run.py')
    transport = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transport)
    for directory in ('native', 'canonical', 'compiled'):
        (out/directory).mkdir(exist_ok=True)
    reference = transport.linux_guest(out/'native', CANONICAL/'image.bzImage',
        {'native': build/'source.native'}, '/native > /native.log\n/bin/busybox cat /native.log',
        append='loglevel=0', cpus=4)
    launch = '/control /control.o{} > /control.log\nstatus=$?\n/bin/busybox cat /control.log\n/bin/busybox test "$status" = 0'
    files = {'control': build/'control', 'control.o': build/'control.o'}
    transport.linux_guest(out/'canonical', CANONICAL/'image.bzImage', files,
        launch.format(' load-only'), append='loglevel=0', cpus=4)
    actual = transport.linux_guest(out/'compiled', args.image.resolve(), files,
        launch.format(''), append='loglevel=0', cpus=4)
    def rows(text):
        return [line.strip() for line in text.splitlines() if line.startswith('MUX input=')]
    expected, observed = rows(reference), rows(actual)
    assert len(expected) == 128 and observed == expected
    summary = dict(differential_cases=128, mismatches=0, vcpus=4,
        canonical_admission=True, source_body_execution=False, wk_admission_delta=None,
        verifier_rules_and_limits_unchanged=True,
        plugin_sha256=hashlib.sha256(args.plugin.read_bytes()).hexdigest(),
        image=str(args.image.resolve()), image_sha256=hashlib.sha256(args.image.read_bytes()).hexdigest(),
        native_image=str(CANONICAL/'image.bzImage'))
    (out/'control-summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))
