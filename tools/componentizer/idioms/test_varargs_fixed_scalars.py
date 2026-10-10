#!/usr/bin/env python3
"""Fixed scalar inputs share the caller's variadic storage; WK owns full runs."""
import argparse
import ctypes
import json
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'linker', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert result.returncode and 'component unit ABI mismatch: shared' in result.stderr
        else:
            result.check_returncode()
        return result.stdout

    opt = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
           '-passes=ebpfos-native-varargs,verify']
    fixture = (HERE / 'fixtures/varargs_fixed_scalars.c').read_text()
    rng = random.Random(1010105)
    vectors = [[x] * 5 for x in (0, 1, 127, 128, 255, 32768, 65535,
                               1 << 31, (1 << 32) - 1, 1 << 63, (1 << 64) - 1)]
    vectors += [[rng.getrandbits(64) for _ in range(5)] for _ in range(256)]

    class Input(ctypes.Structure):
        _fields_ = [('argument', ctypes.c_uint64 * 5), ('result', ctypes.c_uint64)]

    profiles = ('signed char', 'unsigned char', 'short', 'unsigned short',
                'int', 'unsigned', 'long long', 'unsigned long long')
    for index, scalar in enumerate(profiles):
        name = 'width-' + str(index)
        source = args.out / (name + '.c')
        source.write_text(fixture.replace('int fixed,', scalar + ' fixed,'))
        original = args.out / (name + '.bc')
        fixed = args.out / (name + '-fixed.bc')
        run(name + '-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', original])
        run(name + '-lower', [*opt, original, '-o', fixed])
        ir = run(name + '-ir', ['llvm-dis-18', fixed, '-o', '-'])
        header = next(x for x in ir.splitlines() if x.startswith('define') and '@fixed_collect(' in x)
        assert header.count('ptr ') == 5 and ' i' not in header.split('(', 1)[1].split(')', 1)[0]
        assert '!ebpfos.source.value-abi' in header and '__ebpfos_sysv_va_fixed' in ir
        assert 'size: 256' in ir and 'store i32 40' in ir
        assert 'ptrtoint' not in ir and 'inttoptr' not in ir
        assert 'name: "fixed", arg:' not in ir
        assert 'name: "c", arg: 3' in ir and 'name: "d", arg: 4' in ir
        assert 'name: "va_state", arg: 5' in ir
        run(name + '-repeat', [*opt, fixed, '-o', args.out / (name + '-twice.bc')])
        twice = run(name + '-twice-ir', ['llvm-dis-18', args.out / (name + '-twice.bc'), '-o', '-'])
        assert ir.splitlines()[1:] == twice.splitlines()[1:]
        libraries = []
        for arm, bitcode in [('native', original), ('transport', fixed)]:
            path = args.out / (name + '-' + arm + '.so')
            run(name + '-' + arm, ['clang-18', '-O2', '-shared', '-fPIC', bitcode, '-o', path])
            library = ctypes.CDLL(str(path.resolve()))
            library.__v_scalar_driver.argtypes = [ctypes.POINTER(Input)]
            libraries.append(library)
        for words in vectors:
            results = []
            for library in libraries:
                data = Input((ctypes.c_uint64 * 5)(*words), 0)
                library.__v_scalar_driver(ctypes.byref(data))
                results.append(bytes(data))
            assert results[0] == results[1], (scalar, words)

    # Two fixed scalar fields, signed extension, pointer result, and a
    # definition with no va_start still need the guarded incoming frame.
    prefix = 'target triple = "x86_64-unknown-linux-gnu"\ntarget datalayout = "e-p:64:64-i64:64-n32:64"\n'
    source = args.out / 'two-scalars.ll'
    source.write_text(prefix + '''define ptr @shared(ptr %a, i8 signext %x, ptr %b, i64 %y, ptr %c, ptr %d, ...) {
 %n = icmp eq i8 %x, 1
 %m = icmp eq i64 %y, 2
 %both = and i1 %n, %m
 %r = select i1 %both, ptr %a, ptr %d
 ret ptr %r
}
''')
    run('two-scalars', [*opt, source, '-o', args.out / 'two-scalars.bc'])
    ir = run('two-scalars-ir', ['llvm-dis-18', args.out / 'two-scalars.bc', '-o', '-'])
    assert 'define ptr @shared(ptr %a, ptr %b, ptr %c, ptr %d, ptr' in ir
    assert 'va.args.missing:' in ir and 'ret ptr null' in ir
    assert 'sysv-x86_64-gp6-overflow8;1:i8s;3:i64' in ir
    run('two-scalars-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                          args.out / 'two-scalars.bc', '-o', args.out / 'two-scalars.o'])

    # Imported declarations and definitions must choose the same field
    # positions and widths, even though all five physical inputs are pointers.
    # Supply the retained declaration prototype, as image extraction does.
    # A bare Clang extern without its debug description is not a typed import.
    def metadata(bits, definition=False):
        return '''
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "control", directory: ".")
!2 = !DIBasicType(name: "u64", size: 64, encoding: DW_ATE_unsigned)
!3 = ''' + ('distinct ' if definition else '') + '''!DISubprogram(name: "shared", scope: !1, file: !1, line: 1, type: !4, flags: DIFlagPrototyped, spFlags: ''' + ('DISPFlagDefinition, unit: !0' if definition else '0') + ''')
!4 = !DISubroutineType(types: !5)
!5 = !{!2, !6, !6, !7, !6, !6, null}
!6 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!7 = !DIBasicType(name: "integer", size: ''' + str(bits) + ''', encoding: DW_ATE_signed)
!8 = !{i32 2, !"Debug Info Version", i32 3}
'''
    for bits, suffix in [(32, 'matching'), (64, 'different-width')]:
        path = args.out / (suffix + '.ll')
        result = '%r = zext i32 %fixed to i64\nret i64 %r' if bits == 32 else 'ret i64 %fixed'
        path.write_text(prefix + 'define i64 @shared(ptr %a, ptr %b, i' + str(bits) +
                        ' %fixed, ptr %c, ptr %d, ...) !dbg !3 {\n' + result + '\n}\n' + metadata(bits, True))
        run(suffix + '-lower', [*opt, path, '-o', args.out / (suffix + '.bc')])
    caller = args.out / 'caller.ll'
    caller.write_text(prefix + 'declare !dbg !3 i64 @shared(ptr, ptr, i32, ptr, ptr, ...)\n'
                      'define i64 @root(i32 %x) { %r = call i64 (ptr,ptr,i32,ptr,ptr,...) @shared(ptr null,ptr null,i32 %x,ptr null,ptr null)\nret i64 %r }\n' + metadata(32))
    run('caller-lower', [*opt, caller, '-o', args.out / 'caller.bc'])
    (args.out / 'members').write_text('root\nshared\n')
    for suffix in ('matching', 'different-width'):
        (args.out / 'units.tsv').write_text('function\tunit\nroot\tcaller.bc\nshared\t' + suffix + '.bc\n')
        run(suffix + '-link', [args.linker.resolve(), '--members', (args.out / 'members').resolve(),
            '--units', (args.out / 'units.tsv').resolve(), '--out', (args.out / (suffix + '-linked.bc')).resolve(),
            '--graph', (args.out / (suffix + '-graph.tsv')).resolve()], failure=suffix == 'different-width')
    summary = dict(width_profiles=len(profiles), pairs=len(profiles) * len(vectors), differences=0,
                   two_scalar_pointer_result=True, guarded_no_vastart_body=True,
                   separate_unit_width_mismatch_refused=True, pointer_slots_preserved=True,
                   physical_debug_parameters_remapped=True, stock_admission_claim=False)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
