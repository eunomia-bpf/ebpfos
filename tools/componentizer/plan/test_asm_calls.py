#!/usr/bin/env python3
"""Host diagnostics for linked assembly calls; not KVM execution evidence."""
import argparse
import ctypes
import json
from pathlib import Path
import random
import re
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--lifter', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    lifter = args.lifter.resolve()
    commands = []

    def run(label, argv, expected=0):
        argv = list(map(str, argv))
        with (out / (label + '.log')).open('w') as log:
            result = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT)
        commands.append({'label': label, 'argv': argv, 'returncode': result.returncode})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == expected, (label, (out / (label + '.log')).read_text())

    run('assemble', ['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
        HERE / 'fixtures/asm_calls.S', '-o', out / 'calls.o'])
    run('effect-ir', ['clang-18', '-O2', '-fPIC', '-emit-llvm', '-c',
        HERE / 'fixtures/asm_call_effect.c', '-o', out / 'effect.bc'])

    def lift(label, ir, names, expected=0, effect=True):
        # llvm-link drops unused declarations. These are source prototypes
        # consumed by the file lifter rather than ordinary LLVM call operands.
        ir += ('@llvm.compiler.used = appending global [' + str(len(names)) + ' x ptr] [' +
            ', '.join('ptr @' + name for name in names) + '], section "llvm.metadata"\n')
        (out / (label + '.ll')).write_text('target triple = "x86_64-pc-linux-gnu"\n' + ir)
        (out / (label + '.txt')).write_text('\n'.join(names) + '\n')
        run(label + '-assemble-ir', ['llvm-as-18', out / (label + '.ll'), '-o', out / (label + '-input.bc')])
        if effect:
            run(label + '-link-ir', ['llvm-link-18', out / (label + '-input.bc'),
                out / 'effect.bc', '-o', out / (label + '-input.bc')])
        run(label, [lifter, out / (label + '-input.bc'), out / 'calls.o', out / (label + '.txt'),
            out / (label + '.bc'), out / (label + '.json')], expected)
        run(label + '-verify', ['opt-18', '-passes=verify', '-disable-output', out / (label + '.bc')])
        return json.loads((out / (label + '.json')).read_text())['functions']

    records = lift('saved', 'declare i64 @saved_call(i64)\ndeclare void @saved_stack_call()\n',
        ['saved_call', 'saved_stack_call'])
    assert all(record['lifted'] for record in records), records
    run('native', ['clang-18', '-shared', '-fPIC', '-Wl,-Bsymbolic', out / 'calls.o',
        HERE / 'fixtures/asm_call_effect.c', '-o', out / 'native.so'])
    run('lifted', ['clang-18', '-O2', '-shared', '-fPIC', out / 'saved.bc', '-o', out / 'lifted.so'])
    run('saved-ir', ['llvm-dis-18', out / 'saved.bc', '-o', out / 'saved-output.ll'])
    ir = (out / 'saved-output.ll').read_text()
    assert ir.count('call void @call_effect()') == 2
    assert 'unbound.' not in ir
    libraries = [ctypes.CDLL(str(out / name)) for name in ('native.so', 'lifted.so')]
    for library in libraries:
        library.saved_call.argtypes = [ctypes.c_uint64]
        library.saved_call.restype = ctypes.c_uint64
        library.saved_stack_call.restype = None
    rng = random.Random(0x43414c4c)
    seeds = [0, 1, 2**32-1, 2**32, 2**63-1, 2**63, 2**64-1]
    seeds.extend(rng.getrandbits(64) for _ in range(100_000-len(seeds)))
    differences = 0
    for seed in seeds:
        returns = [library.saved_call(seed) for library in libraries]
        for library in libraries:
            library.saved_stack_call()
        counts = [ctypes.c_uint64.in_dll(library, 'call_count').value for library in libraries]
        differences += returns != [seed, seed] or counts[0] != counts[1]
    assert differences == 0

    records = lift('tails', 'declare i64 @scalar_tail64(i32,i64)\n'
        'declare i32 @scalar_tail32(i32,i64)\n', ['scalar_tail64', 'scalar_tail32'])
    assert all(record['lifted'] for record in records), records
    run('tails-shared', ['clang-18', '-O2', '-shared', '-fPIC', out / 'tails.bc', '-o', out / 'tails.so'])
    run('tails-ir', ['llvm-dis-18', out / 'tails.bc', '-o', out / 'tails-output.ll'])
    ir = (out / 'tails-output.ll').read_text()
    assert re.search(r'call [^\n]*i64 @call_scalar64', ir) and re.search(r'call [^\n]*i32 @call_scalar32', ir)
    tail_libraries = [libraries[0], ctypes.CDLL(str(out / 'tails.so'))]
    for library in tail_libraries:
        for name, result in (('scalar_tail64', ctypes.c_uint64), ('scalar_tail32', ctypes.c_uint32)):
            function = getattr(library, name)
            function.argtypes = [ctypes.c_uint32, ctypes.c_uint64]
            function.restype = result
    for seed in seeds:
        x = seed & 0xffffffff
        for name, expected in (
            ('scalar_tail64', (((x + 5) & 0xffffffff) + (~seed & ((1 << 64) - 1))) & ((1 << 64) - 1)),
            ('scalar_tail32', ((x - 7) & 0xffffffff) ^ (seed & 0xffffffff)),
        ):
            assert [getattr(library, name)(x, seed) for library in tail_libraries] == [expected] * 2, (name, seed)

    failures = {}
    for name, signature, diagnostic in (
        ('call_result', 'declare i64 @call_result()\n', 'incoming state'),
        ('call_flags', 'declare i64 @call_flags()\n', 'incoming state'),
        ('call_vector', 'declare i64 @call_vector(ptr)\n', 'incoming state'),
        ('call_direction', 'declare i64 @call_direction(i64)\n', 'direction flag'),
        ('call_offset', 'declare void @call_offset()\n', 'linked scalar C register ABI'),
        ('call_indirect', 'declare void @call_indirect(ptr)\n', 'linked scalar C register ABI'),
    ):
        record = lift(name, signature, [name], 3)[0]
        assert not record['lifted'] and diagnostic in record['failure'], record
        failures[name] = record['failure']
    for label, prototype in (
        ('missing-prototype', ''),
        ('vararg-abi', 'declare void @call_effect(...)\n'),
        ('custom-abi', 'declare fastcc void @call_effect()\n'),
        ('register-abi', 'declare void @call_effect() "ebpfos.asm.register-abi"\n'),
        ('noreturn-abi', 'declare void @call_effect() noreturn\n'),
    ):
        record = lift(label, 'declare i64 @saved_call(i64)\n' + prototype,
            ['saved_call'], 3, effect=False)[0]
        assert not record['lifted'] and 'linked scalar C register ABI' in record['failure'], record
        failures[label] = record['failure']
    for label,prototype in (
        ('argument-abi','declare void @call_effect(i64)\n'),
        ('result-abi','declare i64 @call_effect()\n'),
    ):
        record=lift(label,'declare i64 @saved_call(i64)\n'+prototype,
            ['saved_call'],effect=False)[0]
        assert record['lifted'],record
    for name, diagnostic in (
        ('tail_offset', 'external/indirect branch'),
        ('tail_conditional', 'external/indirect branch'),
        ('tail_indirect', 'external/indirect branch'),
        ('tail_direction', 'direction flag'),
    ):
        record = lift(name, 'declare i64 @' + name + '(i32,i64)\n', [name], 3)[0]
        assert not record['lifted'] and diagnostic in record['failure'], record
        failures[name] = record['failure']
    for label, prototype, diagnostic in (
        ('tail-missing-prototype', '', 'linked scalar C register ABI'),
        ('tail-non-function', '@call_scalar64 = external global i8\n', 'linked scalar C register ABI'),
        ('tail-vararg', 'declare i64 @call_scalar64(i32,i64,...)\n', 'linked scalar C register ABI'),
        ('tail-custom-abi', 'declare fastcc i64 @call_scalar64(i32,i64)\n', 'linked scalar C register ABI'),
        ('tail-register-abi', 'declare i64 @call_scalar64(i32,i64) "ebpfos.asm.register-abi"\n', 'linked scalar C register ABI'),
        ('tail-naked', 'declare i64 @call_scalar64(i32,i64) naked\n', 'linked scalar C register ABI'),
        ('tail-noreturn', 'declare i64 @call_scalar64(i32,i64) noreturn\n', 'linked scalar C register ABI'),
        ('tail-inreg', 'declare i64 @call_scalar64(i32 inreg,i64)\n', 'linked scalar C register ABI'),
        ('tail-wide-argument', 'declare i64 @call_scalar64(i64,i64)\n', 'incompatible declared ABI'),
        ('tail-narrow-result', 'declare i32 @call_scalar64(i32,i64)\n', 'incompatible declared ABI'),
    ):
        record = lift(label, 'declare i64 @scalar_tail64(i32,i64)\n' + prototype,
            ['scalar_tail64'], 3, effect=False)[0]
        assert not record['lifted'] and diagnostic in record['failure'], record
        failures[label] = record['failure']
    summary = {'host_cases': len(seeds), 'differences': differences,
        'tail_host_cases': len(seeds) * 2, 'tail_differences': 0,
        'callee_effects_per_arm': len(seeds)*2, 'negative_controls': failures,
        'stock_admission_attempted': False, 'kvm_execution_attempted': False}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
