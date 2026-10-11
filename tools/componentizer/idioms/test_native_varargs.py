#!/usr/bin/env python3
"""Native argument layout controls. Whole-image admission belongs to WK."""
import argparse
import ctypes
import json
from pathlib import Path
import resource
import random
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'linker', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--units', type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    commands = []

    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append({'label': label, 'argv': argv, 'rc': r.returncode})
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert r.returncode and 'component unit ABI mismatch: shared' in r.stderr
        else:
            r.check_returncode()
        return r.stdout

    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-native-varargs,verify']
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c',
        HERE / 'fixtures/native_varargs.c', '-o', a.out / 'source.bc'])
    run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    text = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    assert 'define internal fastcc' not in text  # Variadic calls use the C ABI.
    assert '@collect(i64' in text and 'ptr nocapture readonly align 8 %va_state' in text
    assert 'call void @llvm.va_start' not in text
    assert 'call void @llvm.va_copy' not in text and 'call void @llvm.va_end' not in text
    assert 'store ptr' in text and 'ptrtoint' not in text
    assert '!ebpfos.source.value-abi' in next(x for x in text.splitlines() if x.startswith('define') and '@collect(' in x)
    assert 'store i32 8' in text and 'store i32 48' in text
    assert '__ebpfos_sysv_va_list' in text and 'arg:trusted' not in text and 'arg:nonnull' not in text
    # Each source call owns a complete save area only until its callee returns.
    # LLVM must see both ends to color the four sequential areas onto one slot.
    assert text.count('call void @llvm.lifetime.start.p0(i64 48, ptr %va.registers') == 4
    assert text.count('call void @llvm.lifetime.end.p0(i64 48, ptr %va.registers') == 4
    collect = text.split('define internal i64 @collect(', 1)[1].split('va.args.missing:', 1)[0]
    assert 'alloca [1 x %struct.__va_list_tag]' in collect
    run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert text.splitlines()[1:] == twice.splitlines()[1:]
    run('native-codegen', ['llc-18', '-filetype=obj', a.out / 'fixed.bc', '-o', a.out / 'fixed.o'])
    run('native-repeat-codegen', ['llc-18', '-filetype=obj', a.out / 'twice.bc', '-o', a.out / 'twice.o'])
    assert (a.out / 'fixed.o').read_bytes() == (a.out / 'twice.o').read_bytes()
    late = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
            '-passes=ebpfos-bpf-fences,verify']
    run('late-copies', [*late, a.out / 'fixed.bc', '-o', a.out / 'late.bc'])
    late_ir = run('late-ir', ['llvm-dis-18', a.out / 'late.bc', '-o', '-'])
    assert 'bpf_va_list_copies lowered=3' in (a.out / 'late-copies.log').read_text()
    assert 'load i32' in late_ir and 'load ptr' in late_ir
    run('late-repeat', [*late, a.out / 'late.bc', '-o', a.out / 'late-twice.bc'])
    late_twice = run('late-twice-ir', ['llvm-dis-18', a.out / 'late-twice.bc', '-o', '-'])
    assert late_ir.splitlines()[1:] == late_twice.splitlines()[1:]

    prefix = 'target triple = "x86_64-unknown-linux-gnu"\ntarget datalayout = "e-p:64:64-i64:64-n32:64"\n'
    for name, body in {
        'floating': 'declare i64 @f(i64, ...)\ndefine i64 @root(i64 %x) { %n = call i64 (i64, ...) @f(i64 %x, double 1.0)\nret i64 %n }\n',
        'wide': 'declare i64 @f(i64, ...)\ndefine i64 @root(i64 %x) { %n = call i64 (i64, ...) @f(i64 %x, i128 1)\nret i64 %n }\n',
        'byvalue': '%s = type { i64 }\ndeclare i64 @f(i64, ...)\ndefine i64 @root(ptr %p) { %n = call i64 (i64, ...) @f(i64 0, ptr byval(%s) %p)\nret i64 %n }\n',
        'escaped': '@saved = global ptr @f\ndeclare i64 @f(i64, ...)\ndefine i64 @root(i64 %x) { %n = call i64 (i64, ...) @f(i64 %x, i64 1)\nret i64 %n }\n',
        'foreign-abi': 'declare i64 @f(i64, ...)\ndefine i64 @root(i64 %x) { %n = call i64 (i64, ...) @f(i64 %x, i64 1)\nret i64 %n }\n',
    }.items():
        source = a.out / (name + '.ll')
        source.write_text((prefix.replace('linux-gnu', 'windows-msvc') if name == 'foreign-abi' else prefix) + body)
        run(name + '-before', ['opt-18', '-passes=verify', source, '-o', a.out / (name + '-before.bc')])
        run(name + '-after', [*opt, source, '-o', a.out / (name + '-after.bc')])
        assert (a.out / (name + '-before.bc')).read_bytes() == (a.out / (name + '-after.bc')).read_bytes()

    fp_body = a.out / 'floating-consumer.c'
    fp_body.write_text('#include <stdarg.h>\nint consume(int first, ...) { va_list ap; va_start(ap,first); double value=va_arg(ap,double); va_end(ap); return (int)value; }\n')
    run('floating-consumer-source', ['clang-18', '-O2', '-emit-llvm', '-c', fp_body,
        '-o', a.out / 'floating-consumer-source.bc'])
    run('floating-consumer-before', ['opt-18', '-passes=verify',
        a.out / 'floating-consumer-source.bc', '-o', a.out / 'floating-consumer-before.bc'])
    run('floating-consumer-lower', [*opt, a.out / 'floating-consumer-before.bc',
        '-o', a.out / 'floating-consumer-after.bc'])
    assert (a.out / 'floating-consumer-before.bc').read_bytes() == (a.out / 'floating-consumer-after.bc').read_bytes()

    # A nonvariadic va_list consumer must lower va_copy without any variadic
    # definitions or declarations in its unit.
    consumer = a.out / 'consumer.c'
    consumer.write_text('#include <stdarg.h>\nint consumer(va_list in) { va_list out; va_copy(out, in); int n=va_arg(out,int); va_end(out); return n; }\n')
    run('consumer-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', consumer, '-o', a.out / 'consumer.bc'])
    run('consumer-lower', [*opt, a.out / 'consumer.bc', '-o', a.out / 'consumer-fixed.bc'])
    consumer_ir = run('consumer-ir', ['llvm-dis-18', a.out / 'consumer-fixed.bc', '-o', '-'])
    assert 'call void @llvm.va_copy' not in consumer_ir and 'call void @llvm.va_end' not in consumer_ir
    assert 'functions=0 calls=0 copies=1' in (a.out / 'consumer-lower.log').read_text()

    declaration = a.out / 'declaration.ll'
    declaration.write_text(prefix + '''declare !dbg !3 i64 @external(i64, ...)
define i64 @root(i64 %x) { %n=call i64 (i64, ...) @external(i64 %x, i64 7)
ret i64 %n }
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "control", directory: ".")
!2 = !DIBasicType(name: "u64", size: 64, encoding: DW_ATE_unsigned)
!3 = !DISubprogram(name: "external", scope: !1, file: !1, line: 1, type: !4, flags: DIFlagPrototyped, spFlags: 0)
!4 = !DISubroutineType(types: !5)
!5 = !{!2, !2, null}
!8 = !{i32 2, !"Debug Info Version", i32 3}
''')
    run('declaration', [*opt, declaration, '-o', a.out / 'declaration.bc'])
    declaration_ir = run('declaration-ir', ['llvm-dis-18', a.out / 'declaration.bc', '-o', '-'])
    assert 'declare !dbg' in declaration_ir and '@external(i64, ptr nocapture readonly align 8)' in declaration_ir

    # A partial list copy and a volatile full copy must retain their byte-copy
    # semantics. Unrelated 24-byte records are not native va_list storage.
    negative = a.out / 'copy-negative.ll'
    negative.write_text('target triple = "bpf"\n' + '''%struct.__va_list_tag = type { i32, i32, ptr, ptr }
%struct.other = type { i32, i32, ptr, ptr }
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly, ptr noalias nocapture readonly, i64, i1 immarg)
define void @root(ptr %source) {
 %list = alloca %struct.__va_list_tag, align 8
 %other = alloca %struct.other, align 8
 call void @llvm.memcpy.p0.p0.i64(ptr align 8 %list, ptr align 8 %source, i64 24, i1 true)
 call void @llvm.memcpy.p0.p0.i64(ptr align 8 %other, ptr align 8 %source, i64 24, i1 false)
 %part = getelementptr i8, ptr %list, i64 4
 call void @llvm.memcpy.p0.p0.i64(ptr align 4 %part, ptr align 4 %source, i64 24, i1 false)
 ret void
}
''')
    run('copy-negative-before', ['opt-18', '-passes=verify', negative, '-o', a.out / 'copy-negative-before.bc'])
    run('copy-negative-after', [*late, negative, '-o', a.out / 'copy-negative-after.bc'])
    assert (a.out / 'copy-negative-before.bc').read_bytes() == (a.out / 'copy-negative-after.bc').read_bytes()

    # Separate units with identical opaque pointer signatures must still agree
    # on whether the last argument represents the compiler's SysV list.
    marker = '"ebpfos.varargs"="sysv-x86_64-gp6-overflow8"'
    (a.out / 'caller.ll').write_text('target triple = "bpf"\ndeclare i64 @shared(i64, ptr align 8) ' + marker + '\ndefine i64 @root(i64 %x) { %n=call i64 @shared(i64 %x, ptr align 8 null)\nret i64 %n }\n')
    run('caller', ['opt-18', '-passes=verify', a.out / 'caller.ll', '-o', a.out / 'caller.bc'])
    (a.out / 'members').write_text('root\nshared\n')
    for name, annotation in [('matching', marker), ('mismatch', '')]:
        source = a.out / (name + '.ll')
        source.write_text('target triple = "bpf"\ndefine i64 @shared(i64 %x, ptr align 8 %state) ' + annotation + ' { ret i64 %x }\n')
        run(name, ['opt-18', '-passes=verify', source, '-o', a.out / (name + '.bc')])
        (a.out / 'units.tsv').write_text('function\tunit\nroot\tcaller.bc\nshared\t' + name + '.bc\n')
        run(name + '-link', [a.linker.resolve(), '--members', (a.out / 'members').resolve(),
            '--units', (a.out / 'units.tsv').resolve(), '--out', (a.out / (name + '-linked.bc')).resolve(),
            '--graph', (a.out / (name + '-graph.tsv')).resolve()], failure=name == 'mismatch')
    # The argument transport retains a pointer result without supplying a
    # pointer-read contract. Compare source effects and return nullness.
    run('pointer-source', ['clang-18', '-O2', '-g', '-DPOINTER_RETURN_CONTROL',
        '-emit-llvm', '-c', HERE / 'fixtures/native_varargs.c', '-o', a.out / 'pointer.bc'])
    run('pointer-lower', [*opt, a.out / 'pointer.bc', '-o', a.out / 'pointer-fixed.bc'])
    pointer_ir = run('pointer-ir', ['llvm-dis-18', a.out / 'pointer-fixed.bc', '-o', '-'])
    header = next(x for x in pointer_ir.splitlines() if x.startswith('define') and '@pointer_collect(' in x)
    assert 'define internal ptr' in header and 'ptr nocapture readonly align 8 %va_state' in header
    assert '!ebpfos.source.value-abi' in header
    assert 'call void @llvm.va_start' not in pointer_ir
    assert 'call void @llvm.va_copy' not in pointer_ir
    run('pointer-repeat', [*opt, a.out / 'pointer-fixed.bc', '-o', a.out / 'pointer-twice.bc'])
    pointer_twice = run('pointer-twice-ir', ['llvm-dis-18', a.out / 'pointer-twice.bc', '-o', '-'])
    assert pointer_ir.splitlines()[1:] == pointer_twice.splitlines()[1:]
    class Input(ctypes.Structure):
        _fields_ = [('argument', ctypes.c_uint64 * 5), ('result', ctypes.c_uint64)]
    libraries = []
    for label, bc in [('pointer-native', 'pointer.bc'), ('pointer-transport', 'pointer-fixed.bc')]:
        run(label, ['clang-18', '-O2', '-shared', '-fPIC', a.out / bc, '-o', a.out / (label + '.so')])
        lib = ctypes.CDLL(str((a.out / (label + '.so')).resolve()))
        lib.__v_scalar_driver.argtypes = [ctypes.POINTER(Input)]
        libraries.append(lib)
    rng = random.Random(1010819)
    vectors = [[x] * 5 for x in [0, 1, 7, 255, (1 << 31), (1 << 32) - 1, (1 << 63), (1 << 64) - 1]]
    vectors += [[rng.getrandbits(64) for _ in range(5)] for _ in range(1024)]
    for words in vectors:
        results = []
        for lib in libraries:
            data = Input((ctypes.c_uint64 * 5)(*words), 0)
            lib.__v_scalar_driver(ctypes.byref(data)); results.append(bytes(data))
        assert results[0] == results[1], words
    direct_cases = {}
    if a.units:
        # This is the existing generic transport control with a real escaped
        # callback path, not a fixture for a selected Linux closure.
        run('escaped-source', ['clang-18', '-O2', '-g', '-DESCAPED_VARARGS_CONTROL',
            '-emit-llvm', '-c', HERE / 'fixtures/native_varargs.c', '-o', a.out / 'escaped-source.bc'])
        run('escaped-prepare', [a.units.resolve(), '--prepare', '--input', a.out / 'escaped-source.bc',
            '--out', a.out / 'escaped-prepared'])
        prepared = a.out / 'escaped-prepared/linked.bc'
        escaped_ir = run('escaped-ir', ['llvm-dis-18', prepared, '-o', '-'])
        assert '@saved_collect = internal global ptr @collect' in escaped_ir
        assert 'define internal i64 @collect(i64' in escaped_ir
        assert escaped_ir.count('call i64 @__ebpfos_direct_varargs_collect(') == 4
        assert 'va_state' in escaped_ir
        assert 'call i64 (i64, ...) %' in escaped_ir  # Original callback path remains.
        run('escaped-repeat', [a.units.resolve(), '--prepare', '--input', prepared,
            '--out', a.out / 'escaped-repeat'])
        repeat = run('escaped-repeat-ir', ['llvm-dis-18', a.out / 'escaped-repeat/linked.bc', '-o', '-'])
        assert escaped_ir.splitlines()[1:] == repeat.splitlines()[1:]
        run('escaped-lower', [*opt, prepared, '-o', a.out / 'escaped-lowered.bc'])
        lowered = run('escaped-lowered-ir', ['llvm-dis-18', a.out / 'escaped-lowered.bc', '-o', '-'])
        assert 'define internal i64 @collect(i64' in lowered and '...)' in next(
            x for x in lowered.splitlines() if x.startswith('define') and '@collect(' in x)
        assert '@__ebpfos_direct_varargs_collect(i64' in lowered and 'va_state' in lowered
        # Exercise the actual preparation/extraction boundary: the direct
        # declaration and separately exported clone retain one logical source
        # prototype and choose the same physical argument-save ABI.
        exports = ('variadic_control', '__ebpfos_direct_varargs_collect')
        unit_lines = ['function\tunit']
        for entry in exports:
            directory = a.out / ('separate-' + entry)
            run(entry + '-extract', [a.units.resolve(), '--input', prepared,
                '--select-function=' + entry, '--out', directory])
            source = next(directory.glob('*.bc'))
            run(entry + '-lower', [*opt, source, '-o', directory / 'lowered.bc'])
            run(entry + '-bpf-target', ['opt-18', '-mtriple=bpf', '-passes=verify',
                directory / 'lowered.bc', '-o', a.out / (entry + '-unit.bc')])
            unit_lines.append(entry + '\t' + entry + '-unit.bc')
        (a.out / 'direct-members').write_text('\n'.join(exports) + '\n')
        (a.out / 'direct-units.tsv').write_text('\n'.join(unit_lines) + '\n')
        run('direct-unit-link', [a.linker.resolve(), '--members', (a.out / 'direct-members').resolve(),
            '--units', (a.out / 'direct-units.tsv').resolve(), '--out', (a.out / 'direct-linked.bc').resolve(),
            '--graph', (a.out / 'direct-graph.tsv').resolve()])
        direct_libraries = []
        for label, bc in [('escaped-native', 'escaped-source.bc'), ('escaped-transport', 'escaped-lowered.bc')]:
            run(label, ['clang-18', '-O2', '-shared', '-fPIC', a.out / bc, '-o', a.out / (label + '.so')])
            direct_libraries.append(ctypes.CDLL(str((a.out / (label + '.so')).resolve())))
        for entry in ('variadic_control', 'escaped_variadic_control'):
            for lib in direct_libraries:
                getattr(lib, entry).argtypes = [ctypes.c_uint64] * 5
                getattr(lib, entry).restype = ctypes.c_uint64
            for words in vectors:
                assert getattr(direct_libraries[0], entry)(*words) == getattr(direct_libraries[1], entry)(*words)
            direct_cases[entry] = len(vectors)
        for name, linkage, suffix, actual, wanted in (
            ('ordinary', 'dso_local', '', 'i64 7', True),
            ('stored-address', 'dso_local', '', 'i64 7', True),
            ('self-address', 'dso_local', '', 'i64 7', True),
            ('mixed-profile', 'dso_local', '', 'i64 7', True),
            ('weak', 'weak dso_local', '', 'i64 7', False),
            ('interposable', '', '', 'i64 7', False),
            ('binding', 'dso_local', ', !ebpfos.binding !0', 'i64 7', False),
            ('binding-call-only', 'dso_local', ', !ebpfos.binding !0', 'i64 7', False),
            ('floating-profile', 'dso_local', '', 'double 1.0', False),
            ('wide-profile', 'dso_local', '', 'i128 1', False),
        ):
            source = a.out / ('direct-' + name + '.ll')
            saved = 'null' if name in ('stored-address', 'binding-call-only') else '@f'
            store = 'store ptr @f, ptr @escape\n' if name == 'stored-address' else ''
            extra = '%fp = call i64 (i64, ...) @f(i64 %x, double 1.0)\n' if name == 'mixed-profile' else ''
            body = 'store ptr @f, ptr @last\n' if name == 'self-address' else ''
            state = '@last = global ptr null\n' if name == 'self-address' else ''
            source.write_text(prefix + state + '@escape = global ptr ' + saved + '\n' +
                'define ' + linkage + ' i64 @f(i64 %x, ...) { ' + body + 'ret i64 %x }\n' +
                'define dso_local i64 @root(i64 %x) { ' + store + extra + '%n = call i64 (i64, ...) @f(i64 %x, ' + actual + ')' + suffix +
                '\nret i64 %n }\n!0 = !{}\n')
            out = a.out / ('direct-' + name)
            run('direct-' + name, [a.units.resolve(), '--prepare', '--input', source, '--out', out])
            ir = run('direct-' + name + '-ir', ['llvm-dis-18', out / 'linked.bc', '-o', '-'])
            assert ('@__ebpfos_direct_varargs_f(' in ir) == wanted, name
            assert '@escape = global ptr ' + saved in ir
            if name == 'self-address': assert ir.count('store ptr @f, ptr @last') == 2
            if name == 'stored-address': assert 'store ptr @f, ptr @escape' in ir
            if name == 'mixed-profile': assert 'call i64 (i64, ...) @f(i64 %x, double 1.000000e+00)' in ir
            if name == 'binding-call-only':
                assert 'call i64 (i64, ...) @f(i64 %x, i64 7)' in ir
                assert 'define dso_local i64 @f(i64' in ir and '...)' in next(
                    x for x in ir.splitlines() if x.startswith('define') and '@f(' in x)
            direct_cases[name] = {'specialized': wanted, 'original_retained': True}
    summary = {'mixed_integer_widths': True, 'pointer_slots_preserved': True,
        'pointer_results_and_logical_prototypes_retained': True,
        'pointer_result_host_pairs': len(vectors), 'pointer_result_differences': 0,
        'va_copy_retains_offset_field_widths': True,
        'repeated_start_and_copy': True, 'fixed_allocas_in_entry': True,
        'idempotent': True, 'unsupported_profiles_unchanged': True,
        'separate_nonvariadic_copy_consumer': True, 'typed_linker_checks_varargs_abi': True,
        'uniqued_declaration_scope': True, 'unrelated_partial_volatile_copies_untouched': True,
        'direct_retained_interface_controls': direct_cases,
        'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
