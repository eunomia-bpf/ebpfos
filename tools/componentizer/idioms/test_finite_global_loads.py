#!/usr/bin/env python3
"""Real mutable reads retain updates and modular addresses; unsafe shapes stay loads."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), returncode=result.returncode))
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert result.returncode == 0, (label, result.stderr)
        return result.stdout

    ir = 'target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"\ntarget triple = "bpf"\n'
    for bits in (8, 16, 32, 64):
        ir += f'@cells_{bits} = internal global [8 x i{bits}] zeroinitializer\n'
        ir += f'''define i64 @read_{bits}(i64 %index) {{
  %p = getelementptr [8 x i{bits}], ptr @cells_{bits}, i64 0, i64 %index
  %v = load i{bits}, ptr %p
  %result = zext i{bits} %v to i64
  ret i64 %result
}}
'''.replace('%result = zext i64 %v to i64', '%result = add i64 %v, 0')
        ir += f'define void @update_{bits}(i64 %seed) {{\n'
        for i in range(8):
            ir += f'  %v{i} = add i64 %seed, {i * 1009}\n'
            value = f'%v{i}'
            if bits < 64:
                ir += f'  %n{i} = trunc i64 %v{i} to i{bits}\n'
                value = f'%n{i}'
            ir += f'  store i{bits} {value}, ptr getelementptr ([8 x i{bits}], ptr @cells_{bits}, i64 0, i64 {i})\n'
        ir += '  ret void\n}\n'
    ir += '@indices = internal global [8 x i64] [i64 7, i64 6, i64 5, i64 4, i64 3, i64 2, i64 1, i64 0]\n'
    ir += '''define i64 @chained(i64 %index) {
  %p = getelementptr [8 x i64], ptr @indices, i64 0, i64 %index
  %i = load i64, ptr %p
  %q = getelementptr [8 x i64], ptr @cells_64, i64 0, i64 %i
  %result = load i64, ptr %q
  ret i64 %result
}
'''
    exclusions = ['weak', 'late', 'external', 'large', 'thread', 'volatile', 'atomic', 'partial', 'view', 'pointers', 'private_bounded']
    for name in exclusions:
        count, bits = (33, 64) if name == 'large' else (8, 64)
        cell = 'ptr' if name == 'pointers' else f'i{bits}'
        array = f'[{count} x {cell}]'
        linkage = {'weak': 'weak', 'late': 'internal externally_initialized', 'external': 'external', 'thread': 'internal thread_local'}.get(name, 'internal')
        initializer = '' if name == 'external' else ' zeroinitializer'
        ir += f'@keep_{name} = {linkage} global {array}{initializer}\n'
        source_type = '[16 x i32]' if name == 'view' else array
        load_type = 'i32' if name in ('partial', 'view') else cell
        operation = 'load volatile' if name == 'volatile' else 'load atomic' if name == 'atomic' else 'load'
        suffix = ' monotonic, align 8' if name == 'atomic' else ''
        ir += f'define {load_type} @keep_{name}_read(i64 %index) {{\n'
        if name == 'private_bounded':
            ir += '  %bounded = and i64 %index, 7\n'
        index = '%bounded' if name == 'private_bounded' else '%index'
        ir += f'''  %p = getelementptr {source_type}, ptr @keep_{name}, i64 0, i64 {index}
  %result = {operation} {load_type}, ptr %p{suffix}
  ret {load_type} %result
}}
'''
    ir += '@bounded_cells = internal global [8 x i64] zeroinitializer\n'
    ir += '''define i64 @bounded_kernel(i64 %index) {
  %i = and i64 %index, 7
  %p = getelementptr [8 x i64], ptr @bounded_cells, i64 0, i64 %i
  %v = load i64, ptr %p
  ret i64 %v
}
'''
    # The private bounded control has an actual compiler storage descriptor;
    # an ordinary kernel global with internal linkage does not imply a map.
    ir = ir.replace('@keep_private_bounded = internal global [8 x i64] zeroinitializer',
        '@keep_private_bounded = internal global [8 x i64] zeroinitializer, !ebpfos.program.storage !0')
    ir += '!0 = !{}\n'
    (a.out / 'source.ll').write_text(ir)
    run('assemble', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin', a.plugin.resolve(), '-passes=ebpfos-constant-table-loads,verify']
    stats = json.loads(run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc']))
    assert stats['finite_global_reads'] == 7 and stats['functions'] == 6, stats
    text = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in exclusions:
        body = text.split('@keep_' + name + '_read(', 1)[1].split('\n}', 1)[0]
        assert body.count('load ') == 1 and 'switch ' not in body, name
    assert 'switch ' in text.split('@bounded_kernel(', 1)[1].split('\n}', 1)[0]
    for bits in (8, 16, 32, 64):
        body = text.split(f'@read_{bits}(', 1)[1].split('\n}', 1)[0]
        assert body.count('load ') == 8 and 'switch ' in body
        assert 'ptrtoint' not in body and 'inttoptr' not in body
    repeat = json.loads(run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc']))
    assert repeat['finite_global_reads'] == 0 and repeat['functions'] == 0
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert text.splitlines()[1:] == twice.splitlines()[1:]
    run('native-input', ['opt-18', '-mtriple=x86_64-pc-linux-gnu', a.out / 'source.bc', '-o', a.out / 'native.bc'])
    run('native-unchanged', [*opt, a.out / 'native.bc', '-o', a.out / 'native-fixed.bc'])
    native = run('native-ir', ['llvm-dis-18', a.out / 'native.bc', '-o', '-'])
    native_fixed = run('native-fixed-ir', ['llvm-dis-18', a.out / 'native-fixed.bc', '-o', '-'])
    assert native.splitlines()[1:] == native_fixed.splitlines()[1:]
    # Do not materialize the external/TLS controls in a host shared library.
    for label in ('source', 'fixed'):
        run(label + '-extract', ['llvm-extract-18', *(f'--func={name}' for name in [*(f'read_{b}' for b in (8,16,32,64)), *(f'update_{b}' for b in (8,16,32,64)), 'chained']), *(f'--glob={name}' for name in ['cells_8','cells_16','cells_32','cells_64','indices']), a.out / (label + '.bc'), '-o', a.out / (label + '-host.bc')])
        run(label + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-relocation-model=pic', '-filetype=obj', a.out / (label + '-host.bc'), '-o', a.out / (label + '.o')])
        run(label + '-library', ['clang-18', '-shared', a.out / (label + '.o'), '-o', a.out / (label + '.so')])
    libs = [ctypes.CDLL(str((a.out / (label + '.so')).resolve())) for label in ('source','fixed')]
    cases = 0
    for seed in (0, 1, 0xabcdef0123456789, 0xffffffffffffffff):
        for bits in (8,16,32,64):
            for lib in libs:
                update = getattr(lib, f'update_{bits}'); update.argtypes = [ctypes.c_uint64]; update(seed)
            functions = [getattr(lib, f'read_{bits}') for lib in libs]
            for fn in functions: fn.argtypes, fn.restype = [ctypes.c_uint64], ctypes.c_uint64
            period = 64 - (bits // 8).bit_length() + 1
            bases = [0] if period == 64 else [0, 1 << period, (-(1 << period)) & ((1 << 64)-1)]
            for base in bases:
                for i in range(8):
                    expected = (seed + i * 1009) & ((1 << bits)-1)
                    assert functions[0](base+i) == functions[1](base+i) == expected, (bits,seed,base,i)
                    cases += 1
        for lib in libs: lib.chained.argtypes,lib.chained.restype = [ctypes.c_uint64],ctypes.c_uint64
        for i in range(8):
            expected = (seed + (7-i)*1009) & ((1 << 64)-1)
            assert libs[0].chained(i) == libs[1].chained(i) == expected
            cases += 1
    summary = dict(host_paired_cases=cases,differences=0,finite_global_reads=7,mutable_updates=4,widths=[8,16,32,64],exclusions=exclusions)
    (a.out / 'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
