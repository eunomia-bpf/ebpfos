#!/usr/bin/env python3
"""Argument-ABI regression controls; admission counts belong to WK."""
import argparse
import json
from pathlib import Path
import resource
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--linker', type=Path, required=True)
    a = parser.parse_args()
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
            assert r.returncode and 'stack arguments are not supported' in r.stderr
        else:
            r.check_returncode()
        return r.stdout

    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    source, fixed, twice = [a.out / (s + '.bc') for s in ('source', 'fixed', 'twice')]
    run('source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
        HERE / 'fixtures/scalar_arg_packets.c', '-o', source])
    run('baseline', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', source,
        '-o', a.out / 'baseline.o'], failure=True)
    run('lower', [*opt, source, '-o', fixed])
    run('repeat', [*opt, fixed, '-o', twice])
    assert fixed.read_bytes() == twice.read_bytes()
    text = run('ir', ['llvm-dis-18', fixed, '-o', '-'])
    prototype = next(line for line in text.splitlines() if line.startswith('define') and '@seven(' in line)
    assert prototype.count(',') == 4 and 'ptr nocapture readonly %scalar_tail' in prototype
    assert 'arg:nonnull' not in text and 'arg:untrusted' not in text
    assert 'scalar.args.missing' in text and '[3 x i64]' in text
    pointer_result = next(line for line in text.splitlines()
                          if line.startswith('define') and '@seven_pointer_result(' in line)
    assert ' ptr @seven_pointer_result(' in pointer_result and pointer_result.count(',') == 4
    pointer_body = text.split(pointer_result, 1)[1].split('\n}', 1)[0]
    assert 'ret ptr null' in pointer_body and 'inttoptr' in pointer_body
    run('bpf-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', fixed,
        '-o', a.out / 'fixed.o'])

    # Sequential and nested source calls must not reserve a different packet
    # for the entire caller invocation. This reproduces the unrolled
    # show_stat packet pressure without its unrelated kernel dependencies.
    stress = a.out / 'lifetimes.bc'
    run('lifetimes-source', ['clang-18', '-target', 'bpf', '-O2', '-g',
        '-emit-llvm', '-c', HERE / 'fixtures/scalar_packet_lifetimes.c', '-o', stress])
    run('lifetimes-lower', [*opt, stress, '-o', a.out / 'lifetimes-fixed.bc'])
    run('lifetimes-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'lifetimes-fixed.bc', '-o', a.out / 'lifetimes.o'])

    # Five pointers cannot fit alongside the scalar array. Varargs and
    # musttail cannot use this scalar ABI rule either.
    arguments = ', '.join('i64 %a' + str(i) for i in range(7))
    values = arguments
    unsupported = a.out / 'unsupported.ll'
    unsupported.write_text('target triple = "bpf"\n' +
        'define i64 @five_pointers(i64 %a, ptr %b, ptr %c, ptr %d, ptr %e, ptr %p) { ret i64 %a }\n' +
        'define ptr addrspace(1) @other_space(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, i64 %f) { ret ptr addrspace(1) null }\n' +
        'declare i64 @varargs(i64, ...)\n' +
        'declare i64 @cast_target(i64, i64, i64, i64, i64, ptr)\n' +
        'define i64 @cast_caller(i64 %a) {\n' +
        ' %n = call i64 @cast_target(i64 %a, i64 0, i64 0, i64 0, i64 0, i64 0)\n ret i64 %n\n}\n' +
        'declare i64 @target(i64, i64, i64, i64, i64, i64, i64)\n' +
        'define i64 @tail(' + arguments + ') {\n' +
        ' %n = musttail call i64 @target(' + values + ')\n ret i64 %n\n}\n')
    run('unsupported-before', ['opt-18', '-passes=verify', unsupported, '-o', a.out / 'unsupported-before.bc'])
    run('unsupported-after', [*opt, unsupported, '-o', a.out / 'unsupported-after.bc'])
    assert (a.out / 'unsupported-before.bc').read_bytes() == (a.out / 'unsupported-after.bc').read_bytes()

    # Native imports have no compiled body that can decode a scalar packet.
    # An ordinary direct global with the same LLVM shape still gets packed.
    imports = a.out / 'imports.ll'
    imports.write_text('target triple = "bpf"\n' +
        'declare i64 @native_seven(i64, i64, i64, i64, i64, i64, i64) section ".ksyms"\n' +
        'define i64 @ordinary_seven(' + arguments + ') { ret i64 %a0 }\n' +
        'define i64 @import_caller() {\n' +
        ' %n = call i64 @native_seven(i64 1, i64 2, i64 3, i64 4, i64 5, i64 6, i64 7)\n' +
        ' %b = call i64 @ordinary_seven(i64 1, i64 2, i64 3, i64 4, i64 5, i64 6, i64 7)\n' +
        ' %r = add i64 %n, %b\n ret i64 %r\n}\n')
    run('imports-lower', [*opt, imports, '-o', a.out / 'imports.bc'])
    native_ir = run('imports-ir', ['llvm-dis-18', a.out / 'imports.bc', '-o', '-'])
    assert 'declare i64 @native_seven(i64, i64, i64, i64, i64, i64, i64) section ".ksyms"' in native_ir
    assert 'call i64 @native_seven(i64 1, i64 2, i64 3, i64 4, i64 5, i64 6, i64 7)' in native_ir
    ordinary = next(line for line in native_ir.splitlines() if line.startswith('define') and '@ordinary_seven(' in line)
    assert ordinary.count(',') == 4 and 'ptr nocapture readonly %scalar_tail' in ordinary

    pointer_source, pointer_fixed = a.out / 'pointers.bc', a.out / 'pointers-fixed.bc'
    run('pointer-source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
        HERE / 'fixtures/scalar_arg_pointer_tail.c', '-o', pointer_source])
    run('pointer-baseline', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', pointer_source,
        '-o', a.out / 'pointers-baseline.o'], failure=True)
    run('pointer-lower', [*opt, pointer_source, '-o', pointer_fixed])
    text = run('pointer-ir', ['llvm-dis-18', pointer_fixed, '-o', '-'])
    prototype = next(line for line in text.splitlines() if line.startswith('define') and '@nine(' in line)
    assert prototype.startswith('define dso_local i64 @nine(ptr noundef readonly %0, ptr noundef readonly %1, i64')
    for name, argument in [('p', 1), ('q', 2), ('x', 3), ('y', 4)]:
        assert f'!DILocalVariable(name: "{name}", arg: {argument},' in text
    assert 'r4,7,0,1,;' in text
    nine_body = text.split('@nine(', 1)[1].split('\n}', 1)[0]
    assert 'store ptr' not in text and 'ptrtoint' not in nine_body
    # Extra numeric-only address arguments no longer consume pointer slots;
    # the remaining real memory pointer stays in a register.
    address_prototype = next(line for line in text.splitlines()
                             if line.startswith('define') and '@five_addresses(' in line)
    assert address_prototype.count('ptr ') == 2
    assert address_prototype.count(',') == 2
    assert 'r0,5,;' in text  # Address words never consume scalar registers.
    offset_prototype = next(line for line in text.splitlines()
                            if line.startswith('define') and '@six_pointer_offsets(' in line)
    assert offset_prototype.count(',') == 2 and offset_prototype.count('ptr ') == 2
    assert 'ebpfos.source.value-abi' in text and '__ebpfos_address_bits' in text
    unused_prototype = next(line for line in text.splitlines()
                            if line.startswith('define') and '@six_with_unused(' in line)
    assert unused_prototype.count('ptr ') == 3 and unused_prototype.count(',') == 4
    assert '__ebpfos_unused_argument' in text
    forward_prototype = next(line for line in text.splitlines()
                             if line.startswith('define') and '@six_forwarded_unused(' in line)
    assert forward_prototype.count('ptr ') == 3 and forward_prototype.count(',') == 4
    read_prototype = next(line for line in text.splitlines()
                          if line.startswith('define') and '@six_with_reads(' in line)
    assert read_prototype.count('ptr ') == 5  # Four memory inputs and the tail.
    assert 'r1,2,3,4,;' in text  # The read address and seed occupy tail words.
    assert '!ebpfos.scalar-tail.addresses' in read_prototype
    assert '!ebpfos.scalar-tail.addresses' in address_prototype
    assert '__ebpfos_read_64_a8_volatile' in text and 'ebpfos.checked.read' in text
    chain_prototype = next(line for line in text.splitlines()
                           if line.startswith('define') and '@six_with_chain(' in line)
    assert chain_prototype.count('ptr ') == 5
    chain_body = text.split('@six_with_chain(', 1)[1].split('\n}', 1)[0]
    assert 'load volatile ptr' not in chain_body and 'inttoptr' in chain_body
    run('pointer-repeat', [*opt, pointer_fixed, '-o', a.out / 'pointers-twice.bc'])
    twice_text = run('pointer-twice-ir', ['llvm-dis-18', a.out / 'pointers-twice.bc', '-o', '-'])
    # LLVM can renumber bitcode metadata kinds during parsing. Require the
    # complete instructions, attributes and debug descriptions to agree.
    assert text.splitlines()[1:] == twice_text.splitlines()[1:]
    run('pointer-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', pointer_fixed,
        '-o', a.out / 'pointers.o'])

    # Native compilation and its seven-register/stack ABI are unchanged.
    native = a.out / 'native.bc'
    run('native', ['clang-18', '-O2', '-g', '-emit-llvm', '-c',
        HERE / 'fixtures/scalar_arg_packets.c', '-o', native])
    run('native-before', ['opt-18', '-passes=verify', native, '-o', a.out / 'native-before.bc'])
    run('native-after', [*opt, native, '-o', a.out / 'native-after.bc'])
    assert (a.out / 'native-before.bc').read_bytes() == (a.out / 'native-after.bc').read_bytes()

    # Clang drops a zero-sized source record even on a public function. Its
    # surviving physical arguments must all have exact whole source bindings.
    empty = a.out / 'empty.bc'
    run('empty-source', ['clang-18', '-target', 'bpf', '-DEMPTY_RECORD_CONTROL',
        '-O2', '-g', '-emit-llvm', '-c', HERE / 'fixtures/scalar_arg_packets.c', '-o', empty])
    run('empty-baseline', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        empty, '-o', a.out / 'empty-before.o'], failure=True)
    run('empty-lower', [*opt, empty, '-o', a.out / 'empty-fixed.bc'])
    empty_ir = run('empty-ir', ['llvm-dis-18', a.out / 'empty-fixed.bc', '-o', '-'])
    empty_prototype = next(line for line in empty_ir.splitlines()
                           if line.startswith('define') and '@v_empty_arguments(' in line)
    assert empty_prototype.count(',') == 4 and empty_prototype.count('ptr ') == 5
    assert 'ebpfos.source.value-abi' in empty_prototype
    assert 'name: "unused", scope:' in empty_ir  # Removed input is no longer a formal.
    assert 'name: "empty_record"' in empty_ir  # Original source type stays reachable.
    run('empty-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'empty-fixed.bc', '-o', a.out / 'empty.o'])
    run('empty-repeat', [*opt, a.out / 'empty-fixed.bc', '-o', a.out / 'empty-twice.bc'])
    repeated = run('empty-twice-ir', ['llvm-dis-18', a.out / 'empty-twice.bc', '-o', '-'])
    assert empty_ir.splitlines()[1:] == repeated.splitlines()[1:]

    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
        '--system-libs', '--libs', 'core', 'irreader', 'bitwriter', 'analysis',
        'transformutils', 'ipo'], text=True).split()
    helper = a.out / 'parameter-debug'
    root = HERE.parents[2]
    run('empty-helper', ['clang++-18', *flags, '-I' + str(root / 'kernel/tools/lib'),
        '-I' + str(root / 'kernel/tools/include'), '-O2',
        HERE.parent / 'component_link/test-parameter-debug.cpp', '-o', helper,
        '-l:libbpf.so.1', '-lelf', '-lz'])
    for variant in ('missing', 'fragment', 'binding-conflict'):
        source = a.out / ('empty-' + variant + '.bc')
        run('empty-' + variant, [helper, '--input', empty, '--parameter=a',
            '--change=' + variant, '--out', source])
        run('empty-' + variant + '-lower', [*opt, source,
            '-o', a.out / ('empty-' + variant + '-fixed.bc')])
        run('empty-' + variant + '-refusal', ['llc-18', '-mtriple=bpf', '-mcpu=v3',
            '-filetype=obj', a.out / ('empty-' + variant + '-fixed.bc'),
            '-o', a.out / ('empty-' + variant + '.o')], failure=True)
    run('empty-records', [helper, '--input', empty, '--records', '--project',
        '--public-whole-values', '--out', a.out / 'empty-records.bc'])
    run('empty-records-lower', [*opt, a.out / 'empty-records.bc', '-o', a.out / 'empty-records-fixed.bc'])
    records_ir = run('empty-records-ir', ['llvm-dis-18', a.out / 'empty-records-fixed.bc', '-o', '-'])
    assert records_ir.splitlines()[1:] == empty_ir.splitlines()[1:]

    run('empty-native', ['clang-18', '-DEMPTY_RECORD_CONTROL', '-O2', '-g', '-emit-llvm',
        '-c', HERE / 'fixtures/scalar_arg_packets.c', '-o', a.out / 'empty-native.bc'])
    run('empty-native-before', ['opt-18', '-passes=verify', a.out / 'empty-native.bc',
        '-o', a.out / 'empty-native-before.bc'])
    run('empty-native-after', [*opt, a.out / 'empty-native.bc', '-o', a.out / 'empty-native-after.bc'])
    assert (a.out / 'empty-native-before.bc').read_bytes() == (a.out / 'empty-native-after.bc').read_bytes()

    # A declaration's uniqued debug scope cannot be mutated like a definition.
    declaration = a.out / 'declaration.ll'
    declaration.write_text('''target triple = "bpf"
declare !dbg !3 i64 @external(i64, i64, i64, i64, i64, i64, i64)
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "control", directory: ".")
!2 = !DIBasicType(name: "u64", size: 64, encoding: DW_ATE_unsigned)
!3 = !DISubprogram(name: "external", scope: !1, file: !1, line: 1, type: !4, flags: DIFlagPrototyped, spFlags: 0)
!4 = !DISubroutineType(types: !5)
!5 = !{!2, !2, !2, !2, !2, !2, !2, !2}
!8 = !{i32 2, !"Debug Info Version", i32 3}
''')
    run('declaration', [*opt, declaration, '-o', a.out / 'declaration.bc'])
    # Packing erases the physical tail types. The real component linker must
    # still refuse incompatible widths/extensions, even without debug records.
    caller = a.out / 'caller.ll'
    caller.write_text('''target triple = "bpf"
declare i64 @shared(i64, i64, i64, i64, i8 signext, i64)
define i64 @root(i64 %x) {
 %n = call i64 @shared(i64 0, i64 0, i64 0, i64 0, i8 signext -1, i64 %x)
 ret i64 %n
}
''')
    run('caller-packet', [*opt, caller, '-o', a.out / 'caller.bc'])
    (a.out / 'members').write_text('root\nshared\n')
    for name, tail in [('good', 'i8 signext'), ('width', 'i64'), ('extension', 'i8 zeroext')]:
        callee = a.out / (name + '.ll')
        callee.write_text('target triple = "bpf"\n' +
            'define i64 @shared(i64 %a, i64 %b, i64 %c, i64 %d, ' + tail + ' %e, i64 %f) { ret i64 %f }\n')
        run(name + '-packet', [*opt, callee, '-o', a.out / (name + '.bc')])
        table = a.out / 'units.tsv'
        table.write_text('function\tunit\nroot\tcaller.bc\nshared\t' + name + '.bc\n')
        argv = [a.linker.resolve(), '--members', (a.out / 'members').resolve(),
            '--units', table.resolve(), '--out', (a.out / ('linked-' + name + '.bc')).resolve(),
            '--graph', (a.out / ('linked-' + name + '.tsv')).resolve()]
        r = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        (a.out / (name + '-link.log')).write_text(r.stdout + r.stderr)
        commands.append({'label': name + '-link', 'argv': list(map(str, argv)), 'rc': r.returncode})
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if name == 'good':
            r.check_returncode()
        else:
            assert r.returncode and 'component unit ABI mismatch: shared' in r.stderr
    summary = {'mixed_width_tail': True, 'nullable_packet_guard': True,
        'late_pointers_retained_in_registers': True,
        'idempotent': True, 'unsupported_shapes_unchanged': True,
        'native_unchanged': True, 'native_import_registers_preserved': True, 'declaration_debug_scope': True,
        'public_empty_record': True, 'incomplete_public_bindings_refused': True,
        'typed_linker_refuses_tail_width_and_extension_mismatches': True,
        'sequential_and_nested_packets_fit_stock_stack': True,
        'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
