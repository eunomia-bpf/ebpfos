#!/usr/bin/env python3
"""Host controls for late zero-count lowering; not an admission count."""
import argparse
import ctypes
import json
import random
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        commands.append(list(map(str, argv)))
        result = subprocess.run(commands[-1], capture_output=True, text=True)
        (out / (label + '.log')).write_text(result.stdout + result.stderr)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    # Both zero-defined and zero-poison forms must lower at either extension
    # point. Unsupported widths/vectors stay available for the real backend
    # to reject; do not reinterpret their source semantics as a 64-bit value.
    value_cases = 0
    for intrinsic in ('cttz', 'ctlz'):
        for width in (32, 64):
            source = out / (intrinsic + str(width) + '.ll')
            source.write_text(
                f'declare i{width} @llvm.{intrinsic}.i{width}(i{width}, i1 immarg)\n'
                f'define i{width} @defined(i{width} %x) {{\n'
                f'%n = call i{width} @llvm.{intrinsic}.i{width}(i{width} %x, i1 false)\n'
                f'ret i{width} %n\n}}\n'
                f'define i{width} @poison(i{width} %x) {{\n'
                f'%n = call i{width} @llvm.{intrinsic}.i{width}(i{width} %x, i1 true)\n'
                f'ret i{width} %n\n}}\n')
            for label, pipeline in (
                ('explicit', 'ebpfos-lower-cttz,verify'),
                ('late', 'default<O2>,verify'),
                ('both', 'ebpfos-lower-cttz,default<O2>,verify'),
            ):
                name = intrinsic + label + str(width)
                bitcode = out / (name + '.bc')
                run(name, ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                           '-passes=' + pipeline, source, '-o', bitcode])
                text = run(name + '-ir', ['llvm-dis-18', bitcode, '-o', '-'])
                assert not any('call' in line and '@llvm.' + intrinsic + '.' in line
                               for line in text.splitlines()), name
                run(name + '-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
                                   '-filetype=obj', bitcode, '-o', out / (name + '.o')])
            # Compile the same intrinsic source both ways, then compare actual
            # machine code over exhaustive small words and sparse/wide words.
            libraries = []
            for label, bitcode in (('before', source), ('after', out / (intrinsic + 'both' + str(width) + '.bc'))):
                library = out / (intrinsic + label + str(width) + '.so')
                run(intrinsic + label + str(width) + '-host',
                    ['clang-18', '-O2', '-shared', '-fPIC', bitcode, '-o', library])
                module = ctypes.CDLL(str(library))
                for symbol in ('defined', 'poison'):
                    function = getattr(module, symbol)
                    function.argtypes = [ctypes.c_uint32 if width == 32 else ctypes.c_uint64]
                    function.restype = function.argtypes[0]
                libraries.append(module)
            mask = (1 << width) - 1
            rng = random.Random(20261008 + width)
            words = set(range(1 << 16)) | {rng.getrandbits(width) for _ in range(4096)}
            for bit in range(width):
                for value in (1 << bit, (1 << bit) - 1, mask ^ (1 << bit), mask ^ ((1 << bit) - 1)):
                    words.add(value)
            for word in words:
                assert libraries[0].defined(word) == libraries[1].defined(word), (intrinsic, width, word)
                if word:
                    assert libraries[0].poison(word) == libraries[1].poison(word), (intrinsic, width, word)
            value_cases += len(words)

    source = out / 'unsupported.ll'
    source.write_text('''declare i16 @llvm.cttz.i16(i16, i1 immarg)
declare <2 x i32> @llvm.cttz.v2i32(<2 x i32>, i1 immarg)
declare i16 @llvm.ctlz.i16(i16, i1 immarg)
declare <2 x i32> @llvm.ctlz.v2i32(<2 x i32>, i1 immarg)
define i16 @small(i16 %x) {
%n = call i16 @llvm.cttz.i16(i16 %x, i1 false)
ret i16 %n
}
define <2 x i32> @vector(<2 x i32> %x) {
%n = call <2 x i32> @llvm.cttz.v2i32(<2 x i32> %x, i1 false)
ret <2 x i32> %n
}
define i16 @small_leading(i16 %x) {
%n = call i16 @llvm.ctlz.i16(i16 %x, i1 false)
ret i16 %n
}
define <2 x i32> @vector_leading(<2 x i32> %x) {
%n = call <2 x i32> @llvm.ctlz.v2i32(<2 x i32> %x, i1 false)
ret <2 x i32> %n
}
''')
    before = out / 'unsupported-before.bc'
    after = out / 'unsupported-after.bc'
    run('unsupported-before', ['opt-18', '-passes=verify', source, '-o', before])
    run('unsupported-after', ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
                             '-passes=ebpfos-lower-cttz,verify', source, '-o', after])
    assert before.read_bytes() == after.read_bytes()
    summary = dict(supported_controls=12, unsupported_controls=4, host_value_cases=value_cases,
                   stock_admission_claim=False)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
