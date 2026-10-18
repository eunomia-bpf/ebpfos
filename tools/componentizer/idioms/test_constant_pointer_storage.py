#!/usr/bin/env python3
"""Dense pointer storage: preserve data identities, NULL and modular addresses."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(name, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (args.out / (name + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(name=name, argv=argv, rc=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    ir = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
@a = internal global [2 x i32] [i32 11, i32 22]
@b = internal global i32 33
@alias = internal alias i32, ptr @b
@packed = internal constant <{ ptr, [2 x ptr], ptr }> <{ ptr @a, [2 x ptr] [ptr null, ptr @alias], ptr getelementptr ([2 x i32], ptr @a, i64 0, i64 1) }>
@plain_storage = internal constant { ptr, ptr } { ptr @a, ptr @b }
@null_storage = internal constant <{ ptr, [3 x ptr] }> zeroinitializer
define internal i64 @identity(ptr %value) {
 %a = icmp eq ptr %value, @a
 %b = icmp eq ptr %value, @b
 %null = icmp eq ptr %value, null
 %field = icmp eq ptr %value, getelementptr ([2 x i32], ptr @a, i64 0, i64 1)
 %r0 = select i1 %field, i64 4, i64 5
 %r1 = select i1 %null, i64 0, i64 %r0
 %r2 = select i1 %b, i64 2, i64 %r1
 %r3 = select i1 %a, i64 1, i64 %r2
 ret i64 %r3
}
'''
    addresses = {
        'flat': ('i64 %i', ' %p = getelementptr ptr, ptr @packed, i64 %i'),
        'view': ('i64 %i', ' %p = getelementptr [24 x ptr], ptr @packed, i64 0, i64 %i'),
        'chain': ('i64 %row, i64 %cell', ' %r = getelementptr [0 x [2 x ptr]], ptr @packed, i64 0, i64 %row\n %p = getelementptr ptr, ptr %r, i64 %cell'),
        'negative': ('i64 %i', ' %r = getelementptr [4 x ptr], ptr @packed, i64 1, i64 %i\n %p = getelementptr ptr, ptr %r, i64 -4'),
        'narrow': ('i8 %i', ' %p = getelementptr ptr, ptr @packed, i8 %i'),
        'plain': ('i64 %i', ' %p = getelementptr ptr, ptr @plain_storage, i64 %i'),
        'nulls': ('i64 %i', ' %p = getelementptr ptr, ptr @null_storage, i64 %i'),
    }
    for name, (parameters, address) in addresses.items():
        ir += f'''define i64 @{name}({parameters}) {{
{address}
 %value = load ptr, ptr %p, align 8
 %result = call i64 @identity(ptr %value)
 ret i64 %result
}}
'''

    exclusions = {
        'mixed': ('internal constant', '<{ ptr, i64 }>', '<{ ptr @a, i64 17 }>'),
        'padding': ('internal constant', '{ ptr, i8 }', '{ ptr @a, i8 1 }'),
        'capacity': ('internal constant', '<{ [129 x ptr] }>', 'zeroinitializer'),
        'mutable': ('internal global', '<{ ptr, ptr }>', '<{ ptr @a, ptr @b }>'),
        'weak': ('weak constant', '<{ ptr, ptr }>', '<{ ptr @a, ptr @b }>'),
        'tls': ('internal thread_local constant', '<{ ptr, ptr }>', '<{ ptr @a, ptr @b }>'),
        'external_init': ('internal externally_initialized constant', '<{ ptr, ptr }>', '<{ ptr @a, ptr @b }>'),
        'undef': ('internal constant', '<{ ptr, ptr }>', '<{ ptr @a, ptr undef }>'),
        'poison': ('internal constant', '<{ ptr, ptr }>', '<{ ptr @a, ptr poison }>'),
        'function': ('internal constant', '<{ ptr, ptr }>', '<{ ptr @a, ptr @callback }>'),
        'inttoptr': ('internal constant', '<{ ptr, ptr }>', '<{ ptr @a, ptr inttoptr (i64 1234 to ptr) }>'),
    }
    ir += 'define internal void @callback() { ret void }\n'
    for name, (kind, ty, value) in exclusions.items():
        ir += f'''@keep_{name} = {kind} {ty} {value}
define ptr @keep_{name}_read(i64 %i) {{
 %p = getelementptr ptr, ptr @keep_{name}, i64 %i
 %value = load ptr, ptr %p, align 8
 ret ptr %value
}}
'''
    for name, address, kind, suffix, scalar in [
        ('volatile', ' %p = getelementptr ptr, ptr @packed, i64 %i', 'volatile ', '', 'ptr'),
        ('atomic', ' %p = getelementptr ptr, ptr @packed, i64 %i', 'atomic ', ' acquire', 'ptr'),
        ('partial', ' %p = getelementptr ptr, ptr @packed, i64 %i', '', '', 'i32'),
        ('unaligned', ' %p = getelementptr i8, ptr @packed, i64 %i', '', '', 'ptr'),
        ('unaligned_constant', ' %r = getelementptr ptr, ptr @packed, i64 %i\n %p = getelementptr i8, ptr %r, i64 1', '', '', 'ptr'),
    ]:
        ir += f'''define {scalar} @keep_{name}_read(i64 %i) {{
{address}
 %value = load {kind}{scalar}, ptr %p{suffix}, align 8
 ret {scalar} %value
}}
'''
        exclusions[name] = None
    ir += '''@keep_address_space = internal addrspace(1) constant <{ ptr, ptr }> <{ ptr @a, ptr @b }>
define ptr @keep_address_space_read(i64 %i) {
 %p = getelementptr ptr, ptr addrspace(1) @keep_address_space, i64 %i
 %value = load ptr, ptr addrspace(1) %p, align 8
 ret ptr %value
}
@keep_pointer_space = internal constant <{ ptr addrspace(1), ptr addrspace(1) }> zeroinitializer
define ptr addrspace(1) @keep_pointer_space_read(i64 %i) {
 %p = getelementptr ptr addrspace(1), ptr @keep_pointer_space, i64 %i
 %value = load ptr addrspace(1), ptr %p, align 8
 ret ptr addrspace(1) %value
}
'''
    exclusions.update(address_space=None, pointer_space=None)
    (args.out / 'source.ll').write_text(ir)
    run('assemble', ['llvm-as-18', args.out / 'source.ll', '-o', args.out / 'source.bc'])
    lower = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()), '-passes=ebpfos-constant-table-loads,verify']
    counts = json.loads(run('lower', [*lower, args.out / 'source.bc', '-o', args.out / 'fixed.bc']))
    assert counts['pointer_table_loads'] == len(addresses), counts
    fixed = run('fixed-ir', ['llvm-dis-18', args.out / 'fixed.bc', '-o', '-'])
    for name in addresses:
        body = fixed.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'load ' not in body, name
    for name in exclusions:
        body = fixed.split('@keep_' + name + '_read(', 1)[1].split('\n}', 1)[0]
        assert 'load ' in body, name
    repeat = json.loads(run('repeat', [*lower, args.out / 'fixed.bc', '-o', args.out / 'twice.bc']))
    assert not any(repeat.values()), repeat
    twice = run('twice-ir', ['llvm-dis-18', args.out / 'twice.bc', '-o', '-'])
    assert fixed.splitlines()[1:] == twice.splitlines()[1:]
    native = run('native-ir', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', args.out / 'source.bc', '-S', '-o', '-'])
    assert not run('native-pass', [*lower, '-mtriple=x86_64-pc-linux-gnu', args.out / 'source.bc', '-S', '-o', args.out / 'native.ll'])
    assert native == (args.out / 'native.ll').read_text()
    libraries = []
    for name in ['source', 'fixed']:
        run(name + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic', '-filetype=obj', args.out / (name + '.bc'), '-o', args.out / (name + '.o')])
        run(name + '-library', ['clang-18', '-shared', args.out / (name + '.o'), '-o', args.out / (name + '.so')])
        libraries.append(ctypes.CDLL(str((args.out / (name + '.so')).resolve())))
    pairs = 0

    def check(name, inputs, expected):
        nonlocal pairs
        for lib in libraries:
            function = getattr(lib, name)
            function.restype = ctypes.c_uint64
            function.argtypes = [ctypes.c_int8 if name == 'narrow' else ctypes.c_int64] * len(inputs)
            assert function(*inputs) == expected, (name, inputs, expected)
        pairs += 1

    period = 1 << 61
    for cell, expected in enumerate([1, 0, 2, 4]):
        for name in ['flat', 'view', 'negative', 'nulls']:
            for wrap in [0, period, -period, 3 * period]:
                check(name, [cell + wrap], 0 if name == 'nulls' else expected)
        check('narrow', [cell], expected)
        for row in [-3, -1, 0, 1, 4, 1 << 60, -(1 << 60)]:
            check('chain', [row, cell - 2 * row], expected)
    for cell, expected in enumerate([1, 2]):
        for wrap in [0, period, -period]:
            check('plain', [cell + wrap], expected)
    summary = dict(pointer_loads=counts['pointer_table_loads'], host_pairs=pairs,
                   exclusions=list(exclusions), differences=0, repeat_stable=True,
                   native_unchanged=True)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
