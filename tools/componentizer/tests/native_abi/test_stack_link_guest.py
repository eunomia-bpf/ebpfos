"""Link native stack-value entries and call their original symbols in KVM."""
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import os
import re
from pathlib import Path
from runtime.native.native_build import additional_symbols
import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.kvm_guest import guest
from tools.aot.elf import ELF
from elftools.elf.elffile import ELFFile
from tools.common import run_logged

# The test body and its C fixture belong to one collected input set. A later
# source edit must not change the driver/module after BPF compilation starts.
_fixture_root = Path(__file__).resolve().parent
_fixture_sources = {name: (_fixture_root / name).read_bytes() for name in (
    'stack.c', 'stack_link.c', 'stack_types.h', 'stack_module.c',
    'stack_link_driver.cpp', 'stack_controls.h', 'types.h', 'StackMakefile')}
_fixture_sources['function_layout.h'] = (ROOT / 'kernel/kernel/ebpfos/function_layout.h').read_bytes()


@pytest.mark.guest
@pytest.mark.function_check
def test_stack_link(guest_arguments, tmp_path):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['out', 'image', 'kernel-build']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--work', type=Path, default=tmp_path)
    parser.add_argument('--codegen', type=Path)
    parser.add_argument("--pahole", type=Path)
    parser.add_argument('--direct-entry', action='store_true')
    parser.add_argument('--trace-entry', action='store_true', help='record cold entry-link function returns with Linux function_graph')
    args = parser.parse_args(guest_arguments)
    args.codegen = args.codegen or toolchain.path('bpf-codegen')
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = work / 'fixture'
    here.mkdir(exist_ok=True)
    for name, content in _fixture_sources.items():
        (here / name).write_bytes(content)

    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    memory_contracts = toolchain.path('test-native_set-native_memory_contracts-plugin')
    boundaries = toolchain.path('test-native_set-source_boundaries-plugin')
    declarations = toolchain.path('test-native_set-source_declarations-plugin')
    # The native object and compiled source carry the same actual C type facts.
    # This is the existing source frontend, with no runtime witness objects.
    frontend = ['-Xclang', '-load', '-Xclang', str(declarations), '-Xclang', '-add-plugin',
                '-Xclang', 'ebpfos-source-declarations', '-Xclang',
                '-plugin-arg-ebpfos-source-declarations', '-Xclang', 'abi-types']
    source_frontend = [*frontend[:-4], '-fpass-plugin='+str(boundaries), '-mstack-alignment=8']
    # A scalar-only call has no over-aligned local to reveal its source ABI.
    # Check both source conventions in the existing compiler/guest function check.
    (work/'alignment.c').write_text('extern unsigned long provider(unsigned long);\n'
        'unsigned long caller(unsigned long x) { return provider(x)+1; }\n')
    for label, flags, required in [('standard', [], 16), ('kernel', ['-mstack-alignment=8'], 8)]:
        source, obj = work/(label+'.bc'), work/(label+'.o')
        run_logged(['clang-18', '-O2', '-g', '-emit-llvm', '-c', *flags, work / 'alignment.c', '-o', source], out / (label + '-alignment-source' + '.log.gz'), env=None)
        lowered = work/(label+'-lowered.bc')
        run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', source, '-o', lowered], out / (label + '-alignment-lower' + '.log.gz'), env=None)
        run_logged([args.codegen.resolve(), lowered, '-o', obj], out / (label + '-alignment-codegen' + '.log.gz'), env=None)
        data = next(section.data for section in ELF(obj, machine=247).sections if section.name=='.BTF')
        tags = re.findall(rb'bpf:stack-args:(\d+):(\d+):(\d+):(\d+)', data)
        assert tags and all(int(tag[3]) >= required for tag in tags), (label, tags)
        if label=='kernel': assert all(int(tag[3])==8 for tag in tags), tags
    run_logged(['clang-18', *source_frontend, '-O2', '-g', '-funsigned-char', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'stack_link.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'), env=None)
    run_logged(['llvm-objcopy-18', '--dump-section=.BTF=' + str(work / 'native.btf'), args.kernel_build.resolve() / 'vmlinux', work / 'native.o'], out / ('native-btf' + '.log.gz'), env=None)
    binder = toolchain.path('test-native_set-typed_kernel_globals')
    run_logged([binder, work / 'source.bc', work / 'native.btf', work / 'bound.bc'], out / ('native-globals' + '.log.gz'), env=None)
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'bound.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'), env=None)
    if args.direct_entry:
        from runtime.link.image import compile_trusted
        native_names = ['compiled7', 'compiled10', 'compiled_byval', 'compiled_rollback',
                        'compiled_sret', 'compiled_pairarg', 'compiled_packed', 'compiled_pair',
                        'compiled_void', 'compiled_alignment', 'compiled_pointer', 'compiled_va_unused',
                        'compiled_va_gp', 'compiled_va_stack', 'compiled_named32', 'compiled_named32_forward', 'compiled_subword', 'compiled_int_result', 'compiled_s8_result', 'compiled_u8_result', 'compiled_s16_result', 'compiled_u16_result', 'compiled_bool_result', 'compiled_record3', 'compiled_record4', 'compiled_record11', 'compiled_record12', 'compiled_record_arg3', 'compiled_record_arg4', 'compiled_record_arg11', 'compiled_record_arg12', 'compiled_gap', 'compiled_tail', 'compiled_gap_stack', 'compiled_tail_stack', 'compiled_union8', 'compiled_union16', 'compiled_union8_stack', 'compiled_union16_stack', 'compiled_fields', 'compiled_wide_fields', 'compiled_fields_stack', 'compiled_wide_fields_stack', 'compiled_empty_union_argument', 'compiled_empty_union_result', 'compiled_empty_union_stack', 'compiled_symbol_call', 'compiled_symbol_choice', 'compiled_packed_input', 'compiled_packed_input_stack', 'compiled_ptr_fields', 'compiled_ptr_fields_stack', 'compiled_va_byval', 'compiled_va_result', 'compiled_field_call', 'compiled_mixed_callx', 'compiled_va_narrow', 'compiled_va_narrow_stack', 'compiled_empty_argument',
                        'compiled_empty_result', 'compiled_int128', 'compiled_pair_stack',
                        'compiled_int128_stack', 'compiled_aligned_stack', 'compiled_int128_rollback']
        registry=work/'native-contexts.def'
        registry.write_text('NATIVE_FUNCTION(native_sleep_value, native_sleep_value, KF_SLEEPABLE)\n')
        direct = compile_trusted([dict(ir=str(work/'bpf.bc'), function=name, target=name, tier='auto')
            for name in [*native_names, '__x64_sys_getpgid']], work/'component',
            driver=toolchain.path('test-whole_kernel-batch_driver'), codegen=args.codegen.resolve(),
            environment={'EBPFOS_NATIVE_SET':str(registry)})
        (work/'program.o').write_bytes(Path(direct[0]['object']).read_bytes())
    else:
        run_logged([args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'), env=None)
    if args.direct_entry:
        run_logged(['clang-18', *source_frontend, '-O2', '-g', '-funsigned-char', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387', '-DP_STACK_IMPORTS', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'stack_link.c', '-o', work / 'caller-source.bc'], out / ('caller-source' + '.log.gz'), env=None)
        native_imports = toolchain.path('test-btf_type_pass-plugin')
        (work/'native-imports.def').write_text(''.join(
            f'NATIVE_FUNCTION({name}, {name}, 0)\n' for name in native_names))
        run_logged(['opt-18', '-load-pass-plugin=' + str(native_imports), '-passes=ebpfos-native-set,verify', work / 'caller-source.bc', '-o', work / 'caller-import.bc'], out / ('caller-import' + '.log.gz'), env={**os.environ, 'EBPFOS_TYPE_BTF': str(work / 'program.o'), 'EBPFOS_NATIVE_SET': str(work / 'native-imports.def')})
        run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'caller-import.bc', '-o', work / 'caller.bc'], out / ('caller-lower' + '.log.gz'), env=None)
        run_logged([args.codegen.resolve(), '-stack-size-section', work / 'caller.bc', '-o', work / 'callers.o'], out / ('caller-codegen' + '.log.gz'), env=None)
    if args.direct_entry:
        # Function addresses need the same source declaration witnesses as
        # production source capture; ABI-only metadata omits extern FUNCs.
        callx_frontend = source_frontend
        run_logged(['clang-18', *callx_frontend, '-O2', '-g', '-funsigned-char', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387', '-DP_STACK_IMPORTS', '-DP_STACK_INDIRECT', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'stack_link.c', '-o', work / 'callx-source.bc'], out / ('callx-source' + '.log.gz'), env=None)
        run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'callx-source.bc', '-o', work / 'callx.bc'], out / ('callx-lower' + '.log.gz'), env=None)
        run_logged([args.codegen.resolve(), '-stack-size-section', work / 'callx.bc', '-o', work / 'callx.o'], out / ('callx-codegen' + '.log.gz'), env=None)
    from tools.aot.frames import frames
    frame_file=work/'frames.tsv'
    frame_values={}
    for obj in ['program.o', 'callers.o', 'callx.o'] if args.direct_entry else ['program.o']:
        frame_values.update(frames(work/obj))
    frame_file.write_text(''.join(f'{name}\t{size}\n' for name,size in frame_values.items()))
    entries = work / 'entries'
    entries.write_text('compiled7\ncompiled10\ncompiled_byval\ncompiled_rollback\ncompiled_sret\ncompiled_pairarg\ncompiled_packed\ncompiled_pair\ncompiled_void\ncompiled_alignment\ncompiled_pointer\n')
    if args.direct_entry:
        with entries.open('a') as stream:
            stream.write('compiled_va_unused\ncompiled_va_gp\ncompiled_va_stack\ncompiled_named32\ncompiled_named32_forward\ncompiled_subword\ncompiled_int_result\ncompiled_s8_result\ncompiled_u8_result\ncompiled_s16_result\ncompiled_u16_result\ncompiled_bool_result\ncompiled_record3\ncompiled_record4\ncompiled_record11\ncompiled_record12\ncompiled_record_arg3\ncompiled_record_arg4\ncompiled_record_arg11\ncompiled_record_arg12\ncompiled_gap\ncompiled_tail\ncompiled_gap_stack\ncompiled_tail_stack\ncompiled_union8\ncompiled_union16\ncompiled_union8_stack\ncompiled_union16_stack\ncompiled_fields\ncompiled_wide_fields\ncompiled_fields_stack\ncompiled_wide_fields_stack\ncompiled_empty_union_argument\ncompiled_empty_union_result\ncompiled_empty_union_stack\ncompiled_symbol_call\ncompiled_symbol_choice\ncompiled_packed_input\ncompiled_packed_input_stack\ncompiled_ptr_fields\ncompiled_ptr_fields_stack\ncompiled_va_byval\ncompiled_va_result\ncompiled_field_call\ncompiled_mixed_callx\ncompiled_va_narrow\ncompiled_va_narrow_stack\n')
    run_logged(['clang-18', '-O2', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/include/uapi'), '-c', ROOT / 'runtime/link/kernel_rule.c', '-o', work / 'kernel_rule.o'], out / ('task-linker' + '.log.gz'), env=None)
    run_logged(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-tests-native_abi-stack_link_driver.o'), work / 'kernel_rule.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'), env=None)
    module = work / 'module'
    module.mkdir(exist_ok=True)
    for name in ['stack_module.c', 'types.h', 'stack_types.h']:
        (module / name).write_bytes((here / name).read_bytes())
    (module / 'Makefile').write_bytes((here / 'StackMakefile').read_bytes())
    additional = additional_symbols(args.kernel_build.resolve()/'vmlinux.symvers',
                                    args.kernel_build.resolve()/'Module.symvers',
                                    module/'sdk.symvers')
    # Source exports and Git checkouts can have different SCM suffixes.
    # Keep the release of the actual SDK image when preparing its headers.
    with (args.kernel_build.resolve() / 'vmlinux').open('rb') as stream:
        native = ELFFile(stream)
        banner = native.get_section_by_name('.symtab').get_symbol_by_name('linux_banner')[0]
        section = native.get_section(banner['st_shndx'])
        stream.seek(section['sh_offset'] + banner['st_value'] - section['sh_addr'])
        release = stream.read(banner['st_size']).split()[2].decode()
    make = ['make', '-C', ROOT / 'kernel', 'O=' + str(args.kernel_build.resolve()),
            'LLVM=-18', 'KERNELRELEASE=' + release]
    # A Native-only SDK has not built modules yet. Kbuild prepares its
    # generated module linker script before the external fixture is linked.
    run_logged([*make, 'modules_prepare'], out / 'module-prepare.log.gz', env=None)
    run_logged([*make, 'M=' + str(module),
                'KBUILD_EXTRA_SYMBOLS=' + str(additional), '-j2', 'KCFLAGS=' + ' '.join([*frontend, '-fpass-plugin=' + str(memory_contracts)]), 'modules'] + (['PAHOLE=' + str(args.pahole.resolve())] if args.pahole else []), out / ('module' + '.log.gz'), env=None)
    trace_setup = trace_finish = ''
    if args.trace_entry:
        trace_setup = '{ /bin/busybox mount -t tracefs tracefs /trace;\necho 0 > /trace/tracing_on;\necho function_graph > /trace/current_tracer;\necho "bpf_entry_link_create entry_prepare bpf_entry_program_address entry_switch entry_call_scan" > /trace/set_ftrace_filter;\necho bpf_entry_link_create > /trace/set_graph_function;\necho funcgraph-retval > /trace/trace_options;\necho 1 > /trace/tracing_on; } > /output/entry-trace-setup 2>&1\n'
        trace_finish = 'echo 0 > /trace/tracing_on\n/bin/busybox cat /trace/trace > /output/entry-trace\necho nop > /trace/current_tracer\n'
    guest(work / 'guest', out, args.image.resolve(),
          {'driver': work / 'driver', 'program.o': work / 'program.o', 'fixture.ko': module / 'p_native_stack.ko',
           **({'callers.o': work/'callers.o','callx.o': work/'callx.o', 'frames.tsv': frame_file} if args.direct_entry else {})},
          '/bin/busybox insmod /fixture.ko > /output/module.log 2>&1\n'
          'echo $? > /output/module.rc\n'
          '/bin/busybox dmesg > /output/module.dmesg 2>&1\n'
          + trace_setup + '/driver /program.o /output' + (' --direct-entry /callers.o /callx.o /frames.tsv' if args.direct_entry else '') +
          ' > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n' + trace_finish,
          'native-entry-stack', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    data = out / 'native-entry-stack'
    assert gzip.decompress((data / 'module.rc.gz').read_bytes()).strip() == b'0'
    assert gzip.decompress((data / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((data / 'results.csv.gz').read_bytes()).decode())))
    assert {row['program'] for row in rows} == {'scalar7', 'scalar10', 'byval24',
        'byval_rollback', 'result24', 'pairarg16', 'result9', 'result16', 'result_void', 'alignment', 'result_pointer', *(['variadic_unused', 'variadic_gp', 'variadic_stack', 'named32', 'named32_forward', 'subword', 'int_result', 's8_result', 'u8_result', 's16_result', 'u16_result', 'bool_result', 'record3', 'record4', 'record11', 'record12', 'record_arg3', 'record_arg4', 'record_arg11', 'record_arg12', 'noclass_gap', 'noclass_tail', 'noclass_gap_stack', 'noclass_tail_stack', 'union8', 'union16', 'union8_stack', 'union16_stack', 'fields32', 'fields128', 'fields32_stack', 'fields128_stack', 'empty_union_argument', 'empty_union_result', 'empty_union_stack', 'symbol_call', 'symbol_choice', 'packed_input', 'packed_input_stack', 'ptr_fields', 'ptr_fields_stack', 'variadic_byval', 'variadic_result', 'variadic_narrow', 'variadic_narrow_stack', 'empty_argument', 'empty_result', 'int128_result', 'pair_stack', 'int128_stack', 'aligned_stack', 'int128_rollback'] if args.direct_entry else [])}
    assert all(row['passed'] == '1' for row in rows)
    if args.direct_entry:
        for row in rows:
            live_tail = row['program'] in ('variadic_gp', 'variadic_stack', 'variadic_narrow', 'variadic_narrow_stack', 'variadic_byval', 'variadic_result')
            assert row['entry_tier'] == 'verified'
            assert int(row['normal_load_rc']) == 0
            if live_tail:
                assert row['caller_tier']=='verified'
                assert row['callx_tier']=='trusted'
            if row['program'] in ('named32', 'named32_forward', 'subword', 'int_result', 's8_result', 'u8_result', 's16_result', 'u16_result', 'bool_result', 'record3', 'record4', 'record11', 'record12', 'record_arg3', 'record_arg4', 'record_arg11', 'record_arg12', 'noclass_gap', 'noclass_tail', 'noclass_gap_stack', 'noclass_tail_stack', 'union8', 'union16', 'union8_stack', 'union16_stack', 'fields32', 'fields128', 'fields32_stack', 'fields128_stack', 'empty_union_argument', 'empty_union_result', 'empty_union_stack', 'symbol_call', 'symbol_choice', 'packed_input', 'packed_input_stack', 'ptr_fields', 'ptr_fields_stack', 'empty_argument', 'empty_result', 'int128_result', 'int128_stack', 'aligned_stack', 'int128_rollback', 'pair_stack'):
                assert row['caller_tier'] == row['callx_tier'] == 'verified'
            if row['program']=='variadic_unused':
                assert row['caller_tier']=='verified'
                assert row['callx_tier']=='trusted'

    if args.direct_entry:
        controls = list(csv.DictReader(io.StringIO(gzip.decompress((data/'controls.csv.gz').read_bytes()).decode())))
        assert controls and all(row['passed'] == '1' for row in controls)
        contexts = list(csv.DictReader(io.StringIO(gzip.decompress((data/'sleepable.csv.gz').read_bytes()).decode())))
        assert contexts and all(row['passed'] == '1' for row in contexts)
        callx_context=list(csv.DictReader(io.StringIO(gzip.decompress((data/'callx-context.csv.gz').read_bytes()).decode())))
        assert callx_context and all(row['passed']=='1' for row in callx_context)
        scalar_types=list(csv.DictReader(io.StringIO(gzip.decompress((data/'scalar-tail-source.csv.gz').read_bytes()).decode())))
        assert scalar_types and all(row['passed']=='1' for row in scalar_types)
        linked_symbols=list(csv.DictReader(io.StringIO(gzip.decompress((data/'symbol-callx-compiled.csv.gz').read_bytes()).decode())))
        assert linked_symbols and all(row['passed']=='1' for row in linked_symbols)
        symbols=list(csv.DictReader(io.StringIO(gzip.decompress((data/'symbol-callx.csv.gz').read_bytes()).decode())))
        assert symbols and all(row['passed']=='1' for row in symbols)
        tails=list(csv.DictReader(io.StringIO(gzip.decompress((data/'unused-tail.csv.gz').read_bytes()).decode())))
        assert tails and all(row['passed']=='1'for row in tails)

    for path in data.glob('*.verifier.gz'):
        assert b'verifier bug' not in gzip.decompress(path.read_bytes())
