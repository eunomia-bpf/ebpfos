#!/usr/bin/env python3
"""Independent BPF entries cannot assume native caller extension bits."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    source = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
@data = internal constant [256 x i64] zeroinitializer
define i64 @byte(i8 zeroext %x) {
 %i = zext i8 %x to i64
 %p = getelementptr [256 x i64], ptr @data, i64 0, i64 %i
 %v = load i64, ptr %p
 ret i64 %v
}
define i64 @signed(i8 signext %x) {
 %i = sext i8 %x to i64
 ret i64 %i
}
define i64 @half(i16 zeroext %x) {
 %i = zext i16 %x to i64
 ret i64 %i
}
define i64 @signed32(i32 signext %x) {
 %i = sext i32 %x to i64
 ret i64 %i
}
define internal i64 @private(i8 zeroext %x) {
 %i = zext i8 %x to i64
 ret i64 %i
}
declare i64 @external(i8 zeroext)
define i64 @caller(i8 zeroext %x) {
 %a = call i64 @byte(i8 zeroext %x)
 %b = call i64 @private(i8 zeroext %x)
 %c = call i64 @external(i8 zeroext %x)
 %d = add i64 %a, %b
 %e = add i64 %d, %c
 ret i64 %e
}
'''
    (a.out / 'source.ll').write_text(source)
    lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-component-subprograms,verify']
    run('lower', [*lower, a.out / 'source.ll', '-o', a.out / 'fixed.bc'])
    after = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ('byte', 'signed', 'half', 'signed32', 'caller'):
        declaration = next(line for line in after.splitlines() if line.startswith('define ') and '@' + name + '(' in line)
        assert 'zeroext' not in declaration and 'signext' not in declaration, declaration
    assert 'define internal i64 @private(i8 zeroext' in after
    assert 'declare i64 @external(i8 zeroext)' in after
    for name in ('byte', 'private', 'external'):
        assert 'call i64 @' + name + '(i8 zeroext %x)' in after
    asm = run('fixed-asm', ['llc-18', '-mcpu=v3', a.out / 'fixed.bc', '-o', '-'])
    assert 'r1 &= 255' in asm.split('byte:', 1)[1].split('.Lfunc_end', 1)[0]
    assert 'r0 &= 65535' in asm.split('half:', 1)[1].split('.Lfunc_end', 1)[0]
    assert 'r0 s>>= 56' in asm.split('signed:', 1)[1].split('.Lfunc_end', 1)[0]
    assert 'r0 s>>= 32' in asm.split('signed32:', 1)[1].split('.Lfunc_end', 1)[0]
    original = run('source-asm', ['llc-18', '-mcpu=v3', a.out / 'source.ll', '-o', '-'])
    assert '255' not in original.split('byte:', 1)[1].split('.Lfunc_end', 1)[0]
    run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    native = a.out / 'native.ll'
    native.write_text(source.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"'))
    run('native', [*lower, native, '-o', a.out / 'native.bc'])
    text = run('native-ir', ['llvm-dis-18', a.out / 'native.bc', '-o', '-'])
    for name, ty, extension in [('byte', 'i8', 'zeroext'), ('signed', 'i8', 'signext'),
                               ('half', 'i16', 'zeroext'), ('signed32', 'i32', 'signext')]:
        assert f'define i64 @{name}({ty} {extension} %x)' in text
    (a.out / 'summary.json').write_text(json.dumps(dict(
        source_argument_widths_retained=True, caller_and_external_extensions_retained=True,
        static_helpers_retained=True, byte_mask_emitted=True, native_extensions_unchanged=True,
        idempotent=True, stock_admission_claim=False), indent=2) + '\n')


if __name__ == '__main__':
    main()
