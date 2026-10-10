#!/usr/bin/env python3
"""Compare scalar checked products with the unchanged LLVM intrinsics on host."""
import argparse
import ctypes
import json
from pathlib import Path
import random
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
        result = subprocess.run(argv, text=True, capture_output=True)
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(argv=argv, returncode=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout + result.stderr

    widths = [1, 7, 8, 16, 31, 32, 33, 48, 63, 64]
    ir = 'target triple = "bpf"\n'
    for width in widths:
        for kind in ('smul', 'umul'):
            intrinsic = f'llvm.{kind}.with.overflow.i{width}'
            ir += f'''declare {{i{width}, i1}} @{intrinsic}(i{width}, i{width})
define void @{kind}{width}(i64 %x, i64 %y, ptr %out) {{
'''
            a, b = '%x', '%y'
            if width != 64:
                ir += f'  %a = trunc i64 %x to i{width}\n  %b = trunc i64 %y to i{width}\n'
                a, b = '%a', '%b'
            ir += f'''  %pair = call {{i{width}, i1}} @{intrinsic}(i{width} {a}, i{width} {b})
  %low = extractvalue {{i{width}, i1}} %pair, 0
  %flag = extractvalue {{i{width}, i1}} %pair, 1
'''
            low = '%low'
            if width != 64:
                ir += f'  %word = zext i{width} %low to i64\n'
                low = '%word'
            ir += f'''  %bit = zext i1 %flag to i64
  store i64 {low}, ptr %out, align 8
  %next = getelementptr i64, ptr %out, i64 1
  store i64 %bit, ptr %next, align 8
  ret void
}}
'''
    ir += '''define {i64, i1} @undefined(i64 %a) {
  %r = call {i64, i1} @llvm.smul.with.overflow.i64(i64 %a, i64 undef)
  ret {i64, i1} %r
}
declare {i64, i1} @llvm.sadd.with.overflow.i64(i64, i64)
define {i64, i1} @keep_add(i64 %a, i64 %b) {
  %r = call {i64, i1} @llvm.sadd.with.overflow.i64(i64 %a, i64 %b)
  ret {i64, i1} %r
}
'''
    # Unsupported vector/wide intrinsics remain for their existing owner.
    ir += '''declare {i128, i1} @llvm.smul.with.overflow.i128(i128, i128)
define {i128, i1} @keep_wide(i128 %a, i128 %b) {
  %r = call {i128, i1} @llvm.smul.with.overflow.i128(i128 %a, i128 %b)
  ret {i128, i1} %r
}
declare {<2 x i32>, <2 x i1>} @llvm.umul.with.overflow.v2i32(<2 x i32>, <2 x i32>)
define {<2 x i32>, <2 x i1>} @keep_vector(<2 x i32> %a, <2 x i32> %b) {
  %r = call {<2 x i32>, <2 x i1>} @llvm.umul.with.overflow.v2i32(<2 x i32> %a, <2 x i32> %b)
  ret {<2 x i32>, <2 x i1>} %r
}
'''
    (args.out / 'source.ll').write_text(ir)
    run('assemble', ['llvm-as-18', args.out / 'source.ll', '-o', args.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
           '-passes=ebpfos-abi-debug,verify']
    first = run('lower', [*opt, args.out / 'source.bc', '-o', args.out / 'fixed.bc'])
    assert first.count('MULTIPLY_OVERFLOW_LOWER ') == 2 * len(widths) + 1
    second = run('repeat', [*opt, args.out / 'fixed.bc', '-o', args.out / 'twice.bc'])
    assert 'MULTIPLY_OVERFLOW_LOWER ' not in second
    run('idempotent', ['llvm-diff-18', args.out / 'fixed.bc', args.out / 'twice.bc'])
    run('native-kept', [*opt, '-mtriple=x86_64-pc-linux-gnu', args.out / 'source.bc',
                        '-o', args.out / 'native-kept.bc'])
    run('native-unchanged', ['llvm-diff-18', args.out / 'source.bc', args.out / 'native-kept.bc'])
    text = run('fixed-ir', ['llvm-dis-18', args.out / 'fixed.bc', '-o', '-'])
    assert 'call { i128, i1 } @llvm.smul.with.overflow.i128' in text
    assert 'call { <2 x i32>, <2 x i1> } @llvm.umul.with.overflow.v2i32' in text
    assert 'call { i64, i1 } @llvm.sadd.with.overflow.i64' in text
    assert 'freeze i64 undef' in text
    selected = [f'--func={kind}{width}' for width in widths for kind in ('smul', 'umul')]
    libraries = []
    for label in ('source', 'fixed'):
        run(label + '-extract', ['llvm-extract-18', *selected, args.out / (label + '.bc'),
                                 '-o', args.out / (label + '-leaf.bc')])
        run(label + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu',
            '-relocation-model=pic', '-filetype=obj', args.out / (label + '-leaf.bc'),
            '-o', args.out / (label + '.o')])
        run(label + '-library', ['clang-18', '-shared', args.out / (label + '.o'),
                                 '-o', args.out / (label + '.so')])
        libraries.append(ctypes.CDLL(str((args.out / (label + '.so')).resolve())))
    run('bpf-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                        args.out / 'fixed-leaf.bc', '-o', args.out / 'program.o'])
    symbols = run('bpf-symbols', ['llvm-nm-18', args.out / 'program.o'])
    assert '__multi3' not in symbols and ' U ' not in symbols
    rng = random.Random(0x64_0f10)
    count = 0
    flags = {}
    for width in widths:
        mask = (1 << width) - 1
        edges = [0, 1, 2, mask, mask - 1, 1 << (width - 1), (1 << (width - 1)) - 1]
        if width > 32:
            edges += [(1 << 32) - 1, 1 << 32, (1 << 32) + 1]
        cases = [(a, b) for a in edges for b in edges]
        cases += [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(4096)]
        if width == 8:
            cases += [(a, b) for a in range(256) for b in range(256)]
        for kind in ('smul', 'umul'):
            functions = [getattr(library, f'{kind}{width}') for library in libraries]
            for fn in functions:
                fn.argtypes = [ctypes.c_uint64, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)]
                fn.restype = None
            observed = set()
            for a, b in cases:
                outputs = []
                for fn in functions:
                    out = (ctypes.c_uint64 * 2)()
                    fn(a, b, out)
                    outputs.append(tuple(out))
                assert outputs[0] == outputs[1], (width, kind, a, b, outputs)
                observed.add(outputs[0][1])
            assert observed == ({0} if width == 1 and kind == 'umul' else {0, 1})
            flags[f'{kind}{width}'] = sorted(observed)
            count += len(cases)
    summary = dict(host_paired_cases=count, differences=0, checked_words=2,
                   lowered_intrinsics=2 * len(widths) + 1, widths=widths, observed_flags=flags,
                   preserved_exclusions=['native target', 'i128', 'vectors', 'nonmultiply'],
                   undefined_operand_frozen=True, bpf_libcalls=0)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
