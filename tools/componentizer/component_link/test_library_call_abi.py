#!/usr/bin/env python3
"""Ordinary LLVM linking must not hide a compiled direct-call ABI mismatch."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--btf', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cases = [
        ('equal', '', 'i64', 'ptr %p, i64 %x', ''),
        ('argument_order', '', 'i64', 'i64 %x, ptr %p', 'physical_prototype'),
        ('result_width', '', 'i32', 'ptr %p, i64 %x', 'physical_prototype'),
        ('arity', '', 'i64', 'ptr %p, i64 %x, i64 0', 'physical_prototype'),
        ('calling_convention', 'fastcc ', 'i64', 'ptr %p, i64 %x', 'calling_convention'),
    ]
    for name, convention, result, operands, reason in cases:
        text = ('target datalayout = "e-m:e-p:64:64-i64:64-n32:64"\n'
                f'define {convention}i64 @callee(ptr %p, i64 %x) {{ ret i64 %x }}\n'
                f'define {result} @caller(ptr %p, i64 %x) {{\n'
                f' %value = call {result} @callee({operands})\n'
                f' ret {result} %value\n}}\n')
        source = args.out / (name + '.ll')
        source.write_text(text)
        bitcode = source.with_suffix('.bc')
        # These are legal opaque-pointer LLVM modules, including the actual
        # reversed pointer/scalar shape observed in the scheduler library.
        subprocess.run(['llvm-as-18', source, '-o', bitcode], check=True)
        subprocess.run(['opt-18', '-passes=verify', bitcode, '-disable-output'], check=True)
        process = subprocess.run([args.tool.resolve(), bitcode, args.btf.resolve()],
                                 capture_output=True)
        (args.out / (name + '.json')).write_bytes(process.stdout)
        data = json.loads(process.stdout)
        failures = data['dependency_failures']
        if reason:
            assert process.returncode == 5 and len(failures) == 1, (name, data)
            assert failures[0] == dict(function='caller', callee='callee',
                                       reason='compiled_call_abi', status=reason), data
        else:
            assert process.returncode == 0 and not failures, (name, data)
        assert not data['source_modified'] and not data['binding_failures']
        print(f'{name},{process.returncode},{reason or "compatible"}', flush=True)

    for name, rejected in [('__ebpfos_checked_status_p4990', True),
                           ('__ebpfos_checked_destructive_status_p4990', True),
                           ('__ebpfos_checked_p4990', True),
                           ('__ebpfos_function_ref_native', False),
                           ('ordinary_native', False)]:
        source = args.out / (name + '.ll')
        source.write_text(f'declare void @{name}() section ".ksyms"\n'
                          f'define void @caller() {{ call void @{name}()\n ret void }}\n')
        process = subprocess.run([args.tool.resolve(), source, args.btf.resolve()], capture_output=True)
        (args.out / (name + '.json')).write_bytes(process.stdout)
        data = json.loads(process.stdout)
        assert process.returncode == (5 if rejected else 0), data
        expected = [dict(function='caller', callee=name, reason='native_dispatch_target_set',
                         status='runtime_targets_unestablished')] if rejected else []
        assert data['dependency_failures'] == expected, data
        assert not data['source_modified'] and not data['binding_failures']
        print(f'{name},{process.returncode},target-set-obligation', flush=True)


if __name__ == '__main__':
    main()
