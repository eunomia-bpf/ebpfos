#!/usr/bin/env python3
"""Exact scalar allocation views; host execution is a compiler diagnostic."""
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

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()

    ir = '''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
target triple = "bpf"
@word = internal global i64 17
@bitmap = internal global [1 x { [2 x i64] }] [{ [2 x i64] } { [2 x i64] [i64 19, i64 23] }]
@packed = internal global <{ i64, [2 x i64] }> <{ i64 29, [2 x i64] [i64 31, i64 37] }>
@sink = internal global ptr null
'''
    bodies = {}
    for name, global_name in [('word', 'word'), ('bitmap', 'bitmap'), ('packed', 'packed')]:
        bodies[name] = f'''define i64 @{name}_read(i32 %index) {{
 %i = sext i32 %index to i64
 %p = getelementptr i64, ptr @{global_name}, i64 %i
 %value = load volatile i64, ptr %p, align 1
 ret i64 %value
}}
'''
    bodies['rmw'] = '''define i64 @rmw(i32 %index, i64 %bits) {
 %i = sext i32 %index to i64
 %p = getelementptr i64, ptr @word, i64 %i
 %old = atomicrmw volatile xor ptr %p, i64 %bits seq_cst, align 8
 ret i64 %old
}
'''
    exclusions = {
        'mixed': ('internal global', '{ i64, i32 }', 'zeroinitializer'),
        'padding': ('internal global', '{ i64, i128 }', 'zeroinitializer'),
        'pointer': ('internal global', '{ i64, ptr }', 'zeroinitializer'),
        'float': ('internal global', '{ i64, double }', 'zeroinitializer'),
        'weak': ('weak global', 'i64', '17'),
        'external': ('external global', 'i64', ''),
        'tls': ('internal thread_local global', 'i64', '17'),
        'percpu': ('internal global', 'i64', '17, section ".data..percpu"'),
    }
    for name, (kind, ty, init) in exclusions.items():
        ir += f'@keep_{name} = {kind} {ty} {init}\n'
        bodies['keep_' + name] = bodies['word'].replace('@word_read', '@keep_' + name + '_read').replace(
            'ptr @word,', 'ptr @keep_' + name + ',')
    for name, body in {
        'partial': bodies['word'].replace('load volatile i64', 'load volatile i32').replace(
            'ret i64 %value', '%wide = zext i32 %value to i64\n ret i64 %wide'),
        'escape': bodies['word'].replace(' %value = load', ' store ptr %p, ptr @sink\n %value = load'),
        'wide': bodies['word'].replace(' %i = sext i32 %index to i64\n', '').replace(
            'i32 %index', 'i64 %index').replace('ptr @word, i64 %i', 'ptr @word, i64 %index'),
        'offset': bodies['word'].replace(' %value = load', ' %q = getelementptr i8, ptr %p, i64 1\n %value = load').replace('ptr %p, align', 'ptr %q, align'),
    }.items():
        exclusions[name] = None
        bodies['keep_' + name] = body.replace('@word_read', '@keep_' + name + '_read')
    ir += ''.join(bodies.values())
    (args.out / 'source.ll').write_text(ir)
    passes = '-passes=function(ebpfos-constant-pointer-offsets),verify'
    run('lower', ['opt-18', '-load-pass-plugin=' + str(args.plugin), passes, '-S',
                  args.out / 'source.ll', '-o', args.out / 'lowered.ll'])
    lowered = (args.out / 'lowered.ll').read_text()
    for name in bodies:
        symbol = name if name == 'rmw' else name + '_read'
        body = lowered.split('@' + symbol + '(', 1)[1].split('\n}', 1)[0]
        if name.startswith('keep_'):
            assert 'array.row.index' not in body and (
                'ptr @word, i64 %index' in body if name == 'keep_wide' else 'i64 %i' in body), name
        elif name in ('word', 'rmw'):
            assert 'array.row.index = urem i64 %i, 1' in body, name
        else:
            assert 'array.row.index = urem i64 %i, ' + ('2' if name == 'bitmap' else '3') in body, name
    assert 'atomicrmw volatile xor ptr' in lowered and 'seq_cst, align 8' in lowered
    run('repeat', ['opt-18', '-load-pass-plugin=' + str(args.plugin), passes, '-S',
                   args.out / 'lowered.ll', '-o', args.out / 'repeated.ll'])
    normalize = lambda text: '\n'.join(l for l in text.splitlines() if not l.startswith('; ModuleID'))
    assert normalize(lowered) == normalize((args.out / 'repeated.ll').read_text())
    native = ir.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"')
    (args.out / 'native.ll').write_text(native)
    run('native-before', ['opt-18', '-passes=verify', '-S', args.out / 'native.ll',
                          '-o', args.out / 'native-before.ll'])
    run('native-pass', ['opt-18', '-load-pass-plugin=' + str(args.plugin), passes, '-S',
                        args.out / 'native.ll', '-o', args.out / 'native-after.ll'])
    assert normalize((args.out / 'native-before.ll').read_text()) == normalize(
        (args.out / 'native-after.ll').read_text())
    libraries = []
    for variant, source in [('before', ir), ('after', lowered)]:
        source = source.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"').replace(
            '@keep_external = external global i64', '@keep_external = internal global i64 0')
        path = args.out / (variant + '.ll')
        path.write_text(source)
        run(variant, ['clang-18', '-O2', '-shared', '-fPIC', path, '-o', args.out / (variant + '.so')])
        libraries.append(ctypes.CDLL(str((args.out / (variant + '.so')).resolve())))
    pairs = 0
    for name, values in [('word', [17]), ('bitmap', [19, 23]), ('packed', [29, 31, 37])]:
        for lib in libraries:
            fn = getattr(lib, name + '_read'); fn.argtypes = [ctypes.c_int32]; fn.restype = ctypes.c_uint64
        for index, value in enumerate(values):
            assert [getattr(lib, name + '_read')(index) for lib in libraries] == [value, value]
            pairs += 1
    for lib in libraries:
        lib.rmw.argtypes = [ctypes.c_int32, ctypes.c_uint64]; lib.rmw.restype = ctypes.c_uint64
    for bits in [0, 1, 1 << 63, (1 << 64) - 1, 0x123456789abcdef0]:
        assert libraries[0].rmw(0, bits) == libraries[1].rmw(0, bits)
        assert libraries[0].word_read(0) == libraries[1].word_read(0)
        pairs += 1
    (args.out / 'summary.json').write_text(json.dumps(dict(pairs=pairs, supported=4,
        exclusions=len(exclusions), repeat_stable=True, native_unchanged=True), indent=2) + '\n')
    print(f'{pairs} host pairs, {len(exclusions)} exclusions')


if __name__ == '__main__':
    main()
