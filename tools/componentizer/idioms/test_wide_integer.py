#!/usr/bin/env python3
"""Check both result words against native IR and exact modular arithmetic."""
import argparse
import ctypes
import json
from pathlib import Path
import random
import subprocess

IR = '''target triple = "bpf"
define void @product(i64 %al, i64 %ah, i64 %bl, i64 %bh, ptr %out) {
  %a0 = zext i64 %al to i128
  %a1 = zext i64 %ah to i128
  %a2 = shl i128 %a1, 64
  %a = or i128 %a0, %a2
  %b0 = zext i64 %bl to i128
  %b1 = zext i64 %bh to i128
  %b2 = shl i128 %b1, 64
  %b = or i128 %b0, %b2
  %p = mul i128 %a, %b
  %low = trunc i128 %p to i64
  %shift = lshr i128 %p, 64
  %high = trunc i128 %shift to i64
  store i64 %low, ptr %out, align 8
  %next = getelementptr i64, ptr %out, i64 1
  store i64 %high, ptr %next, align 8
  ret void
}
define i64 @keep64(i64 %a, i64 %b) { %p = mul i64 %a, %b
ret i64 %p }
define void @word_product(i64 %a, i64 %b, ptr %out) {
  %aa = zext i64 %a to i128
  %bb = zext i64 %b to i128
  %p = mul i128 %aa, %bb
  %low = trunc i128 %p to i64
  %upper = lshr i128 %p, 64
  %high = trunc i128 %upper to i64
  store i64 %low, ptr %out, align 8
  %next = getelementptr i64, ptr %out, i64 1
  store i64 %high, ptr %next, align 8
  ret void
}
define i256 @keep256(i256 %a, i256 %b) { %p = mul i256 %a, %b
ret i256 %p }
define <2 x i128> @keep_vector(<2 x i128> %a, <2 x i128> %b) {
%p = mul <2 x i128> %a, %b
ret <2 x i128> %p }
define i128 @flags(i128 %a, i128 %b) { %p = mul nuw nsw i128 %a, %b
ret i128 %p }
define i128 @undefined(i128 %a) { %p = mul i128 %a, undef
ret i128 %p }
'''
for opcode in ('shl', 'lshr', 'ashr'):
    IR += f'''define void @{opcode}(i64 %lo, i64 %hi, i64 %count, ptr %out) {{
  %a0 = zext i64 %lo to i128
  %a1 = zext i64 %hi to i128
  %a2 = shl i128 %a1, 64
  %a = or i128 %a0, %a2
  %bits = zext i64 %count to i128
  %value = {opcode} i128 %a, %bits
  %low = trunc i128 %value to i64
  %upper = lshr i128 %value, 64
  %high = trunc i128 %upper to i64
  store i64 %low, ptr %out, align 8
  %next = getelementptr i64, ptr %out, i64 1
  store i64 %high, ptr %next, align 8
  ret void
}}
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, text=True, capture_output=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(argv=argv, returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    (a.out / 'source.ll').write_text(IR)
    run('assemble', ['llvm-as-18', a.out / 'source.ll', '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-wide-integers,verify']
    first = json.loads(run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc']))
    assert first == dict(wide_products=4, wide_shifts=3, functions=7), first
    second = json.loads(run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc']))
    assert second == dict(wide_products=0, wide_shifts=0, functions=0), second
    text = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert text.splitlines()[1:] == twice.splitlines()[1:]
    assert 'mul i128' not in text and 'mul nuw' not in text and 'mul nsw' not in text
    assert 'mul i64' in text and 'mul i256' in text and 'mul <2 x i128>' in text
    assert 'freeze i128 undef' in text
    assert text.count('product.wide:') == 1, 'only the zero-extended word product gets a narrow branch'
    run('native-kept', [*opt, '-mtriple=x86_64-pc-linux-gnu', a.out / 'source.bc',
                       '-o', a.out / 'native-kept.bc'])
    run('native-unchanged', ['llvm-diff-18', a.out / 'source.bc', a.out / 'native-kept.bc'])
    libraries = []
    for label in ('source', 'fixed'):
        unit = a.out / (label + '-leaf.bc')
        run(label + '-leaf', ['llvm-extract-18', '--func=product', '--func=word_product', '--func=shl', '--func=lshr',
            '--func=ashr', a.out / (label + '.bc'), '-o', unit])
        run(label + '-host-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu',
            '-relocation-model=pic', '-filetype=obj', unit, '-o', a.out / (label + '.o')])
        run(label + '-host-library', ['clang-18', '-shared', a.out / (label + '.o'),
            '-o', a.out / (label + '.so')])
        library = ctypes.CDLL(str((a.out / (label + '.so')).resolve()))
        fn = library.product
        fn.argtypes = [ctypes.c_uint64] * 4 + [ctypes.POINTER(ctypes.c_uint64)]
        fn.restype = None
        libraries.append(library)
    run('bpf-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'fixed-leaf.bc', '-o', a.out / 'bpf.o'])
    symbols = run('bpf-symbols', ['llvm-nm-18', a.out / 'bpf.o'])
    assert '__multi3' not in symbols and ' U ' not in symbols
    mask = (1 << 64) - 1
    edges = [0, 1, 2, (1 << 32) - 1, 1 << 32, (1 << 32) + 1,
             (1 << 63) - 1, 1 << 63, mask - 1, mask]
    cases = [(al, ah, bl, bh) for al in edges for ah in edges for bl in edges for bh in edges]
    rng = random.Random(0x12864)
    cases += [tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(50000)]
    for words in cases:
        al, ah, bl, bh = words
        exact = ((ah << 64) | al) * ((bh << 64) | bl)
        expected = (exact & mask, (exact >> 64) & mask)
        for library in libraries:
            out = (ctypes.c_uint64 * 2)()
            library.product(*words, out)
            assert tuple(out) == expected, (words, tuple(out), expected)
    word_cases = [(a, b) for a in edges for b in edges]
    word_cases += [(rng.getrandbits(32), rng.getrandbits(32)) for _ in range(10000)]
    word_cases += [(rng.getrandbits(64), rng.getrandbits(64)) for _ in range(10000)]
    for library in libraries:
        fn = library.word_product
        fn.argtypes = [ctypes.c_uint64, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)]
        fn.restype = None
        for left, right in word_cases:
            out = (ctypes.c_uint64 * 2)()
            fn(left, right, out)
            exact = left * right
            assert tuple(out) == (exact & mask, exact >> 64), (left, right, tuple(out))
    shift_cases = [(lo, hi, count) for lo in edges for hi in edges for count in range(128)]
    shift_cases += [(rng.getrandbits(64), rng.getrandbits(64), rng.randrange(128)) for _ in range(50000)]
    for opcode in ('shl', 'lshr', 'ashr'):
        functions = [getattr(library, opcode) for library in libraries]
        for fn in functions:
            fn.argtypes = [ctypes.c_uint64] * 3 + [ctypes.POINTER(ctypes.c_uint64)]
            fn.restype = None
        for lo, hi, count in shift_cases:
            value = (hi << 64) | lo
            if opcode == 'ashr' and hi >> 63:
                value -= 1 << 128
            result = value << count if opcode == 'shl' else value >> count
            expected = (result & mask, (result >> 64) & mask)
            for fn in functions:
                out = (ctypes.c_uint64 * 2)()
                fn(lo, hi, count, out)
                assert tuple(out) == expected, (opcode, lo, hi, count, tuple(out), expected)
    summary = dict(host_paired_cases=len(cases), differences=0,
                   host_paired_word_cases=len(word_cases),
                   host_paired_shift_cases=3 * len(shift_cases),
                   checked_words=2, bpf_libcalls=0, **first)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
