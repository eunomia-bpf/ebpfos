"""Inspect real backend output at the compiler/JIT boundary; no execution claim."""
import os
from pathlib import Path
import struct
import subprocess

import pytest
from tools.aot.elf import ELF

HEADER = struct.Struct('<IIHH7I4H4I')


@pytest.mark.parametrize('declarations, result_type, body, expected', [
    ('', 'i64', 'call void asm sideeffect ".error \\22intentional native assembler rejection\\22", ""()\n ret i64 0',
     'intentional native assembler rejection'),
    ('', 'i64', 'call void asm sideeffect "nop", "~{not_a_native_register}"()\n ret i64 0',
     'unsupported clobber {not_a_native_register}'),
    ('', 'i64', '%v = call double asm sideeffect "fld1", "=f"()\n ret i64 0',
     'x87 outputs need fixed stack registers'),
    ('', 'i64', '%v = call double asm sideeffect "fld $1", "={st},{st(1)}"(double 1.0)\n ret i64 0',
     'x87 stack inputs and outputs must be contiguous'),
    ('declare i64 @llvm.read_register.i64(metadata)\n!0 = !{!"unmapped"}', 'i64',
     '%stack = call i64 @llvm.read_register.i64(metadata !0)\n ret i64 %stack',
     'Named registers not implemented for this target'),
    ('declare void @llvm.write_register.i64(metadata, i64)\n!0 = !{!"unmapped"}', 'void',
     'call void @llvm.write_register.i64(metadata !0, i64 0)\n ret void',
     'Named registers not implemented for this target'),
])
def test_backend_rejection_is_a_body_outcome(tmp_path, declarations, result_type, body, expected):
    from runtime.link.pipeline import BackendFailure, emit

    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    source, output = tmp_path/'bad.ll', tmp_path/'program.o'
    source.write_text('target triple = "bpf"\n'
        'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n' +
        declarations + '\ndefine ' + result_type + ' @bad() {\n ' + body + '\n}\n')
    with pytest.raises(BackendFailure) as rejected:
        emit(tmp_path, source, output, codegen=compiler)
    assert rejected.value.returncode == 8
    diagnostic = (tmp_path/'codegen.log').read_text()
    assert expected in diagnostic
    assert 'LLVM ERROR:' in diagnostic
    assert not output.exists()

    # The caller can continue emitting other complete functions after the
    # backend's ordinary rejection, using the same production boundary.
    source.write_text('''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
define i64 @good() { ret i64 42 }
''')
    emit(tmp_path, source, output, codegen=compiler, name='good-codegen')
    assert [name for _, name, _, _, _ in ELF(output, machine=247).functions()] == ['good']


@pytest.mark.parametrize('name, width, register', [
    ('rsp', 64, 11), ('esp', 32, 11),
    ('rbp', 64, 14), ('ebp', 32, 14),
    ('r14', 64, 8), ('r15', 64, 9),
])
def test_named_native_registers(tmp_path, name, width, register):
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    source = tmp_path/'register.ll'
    source.write_text(f'''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
declare i{width} @llvm.read_register.i{width}(metadata)
declare void @llvm.write_register.i{width}(metadata, i{width})
define i{width} @read_reg() {{
  %v = call i{width} @llvm.read_register.i{width}(metadata !0)
  ret i{width} %v
}}
define void @write_reg(i{width} %v) {{
  call void @llvm.write_register.i{width}(metadata !0, i{width} %v)
  ret void
}}
define i{width} @inline_read() {{
  %v = call i{width} asm sideeffect "", "={{{name}}}"()
  ret i{width} %v
}}
!0 = !{{!"{name}"}}
''')
    rows, functions = compile_fixture(tmp_path, source)
    assert rows['inline_read']['bindings'][0][1] == register
    move = 0xbf if width == 64 else 0xbc
    assert any(op == move and regs >> 4 == register
               for op, regs, off, imm in functions['read_reg'])
    if name in ('r14', 'r15'):
        # Native LLVM also removes a write-only callee-saved register value
        # at return. These names are accepted by its IR backend, though Clang
        # rejects them as C global register variables on this target.
        assert functions['write_reg'] == [(0x95, 0, 0, 0)]
    else:
        assert any(op == move and regs & 15 == register
                   for op, regs, off, imm in functions['write_reg'])


@pytest.mark.parametrize('intrinsic', ['frameaddress.p0', 'returnaddress'])
@pytest.mark.parametrize('depth', [0, 1, 3])
def test_native_frame_intrinsics(tmp_path, intrinsic, depth):
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    source, output = tmp_path/'frame.ll', tmp_path/'frame.o'
    source.write_text(f'''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
declare ptr @llvm.{intrinsic}(i32 immarg)
define ptr @snapshot() {{
 %address = call ptr @llvm.{intrinsic}(i32 {depth})
 ret ptr %address
}}
''')
    subprocess.run([compiler, source, '-o', output], check=True)
    image = ELF(output, machine=247)
    _, _, section, start, size = next(image.functions())
    code = list(struct.iter_unpack('<BBhi', image.sections[section].data[start:start+size]))
    # The incoming native frame must stay distinct from an aligned local base.
    assert any(op in (0xbf, 0x79) and regs >> 4 == 14 for op, regs, _, _ in code)
    offsets = [offset for op, _, offset, _ in code if op == 0x79]
    assert offsets == [0] * depth + ([8] if intrinsic == 'returnaddress' else [])


def compile_fixture(tmp_path, source=None):
    codegen = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    path = tmp_path / 'program.o'
    subprocess.run([codegen, source or Path(__file__).with_name('native_sequence_fixture.ll'),
                    '-o', path], check=True)
    obj = ELF(path, machine=247)
    records = next(s.data for s in obj.sections if s.name == '.bpf.native')
    result, ordinary = {}, {}
    for _, name, section, start, size in obj.functions():
        code = list(struct.iter_unpack('<BBhi', obj.sections[section].data[start:start + size]))
        ordinary[name] = code
        for slot, (op, regs, off, record) in enumerate(code):
            if (op, regs) != (0x85, 0x50):
                continue
            assert off == 0 and record % 8 == 0
            header = HEADER.unpack_from(records, record)
            assert header[0] == 0x3151534e and header[2:4] == (1, 64)
            assert header[1] % 8 == 0 and header[-4:] == (0, 0, 0, 0)
            nested = tmp_path / (name + '.o')
            nested.write_bytes(records[record + header[5]:record + header[5] + header[6]])
            native = ELF(nested)
            bindings = [struct.unpack_from('<HBBHH', records, record + header[7] + i * 8)
                        for i in range(header[8])]
            targets = [struct.unpack_from('<Ii', records, record + header[9] + i * 8)
                       for i in range(header[10])]
            result[name] = dict(header=header, bindings=bindings, targets=targets,
                                sections={s.name: s for s in native.sections},
                                object=native, slot=slot, code=code)
    return result, ordinary


@pytest.mark.parametrize('width', [8, 16, 32, 64])
@pytest.mark.parametrize('dialect', ['', 'inteldialect '])
@pytest.mark.parametrize('constraint, name', [('ax', b'rax'), ('r8', b'r8')])
def test_full_register_name(tmp_path, width, dialect, constraint, name):
    source = tmp_path/'full-register-name.ll'
    source.write_text(f'''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
define void @register_name(i{width} %value) {{
 call void asm sideeffect {dialect}".pushsection .rodata.name,\\22a\\22; .asciz \\22${{0:V}}\\22; .popsection", "{{{constraint}}}"(i{width} %value)
 ret void
}}
''')
    rows, _ = compile_fixture(tmp_path, source)
    assert rows['register_name']['sections']['.rodata.name'].data == name + b'\0'


def test_extended_integer_asm_carrier(tmp_path):
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    source, output = tmp_path/'extended.ll', tmp_path/'extended.o'
    source.write_text('''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
define void @identity(ptr %input,ptr %output) {
 %v=load x86_fp80,ptr %input
 %r=call x86_fp80 asm sideeffect "", "=r,0"(x86_fp80 %v) #0
 store x86_fp80 %r,ptr %output
 ret void
}
attributes #0 = { "bpf.asm" }
''')
    subprocess.run([compiler, source, '-o', output], check=True)
    image = ELF(output, machine=247)
    assert not any(s.name == '.bpf.native' for s in image.sections)


def test_backend_native_sequences(tmp_path):
    rows, ordinary = compile_fixture(tmp_path)
    # The production packager supplies the DI/BTF native-frame contract.
    # Raw untyped fragments alone cannot expose its local-address pressure.
    from tests.toolchain import build
    typed = tmp_path/'typed-high'
    typed.mkdir()
    packaged = typed/'load.bc'
    packager = os.environ.get('KOP_BINDING_CENSUS_UNIT') or build('../aot/census_unit.cpp')
    subprocess.run([packager, Path(__file__).with_name('native_sequence_fixture.ll'),
                    'fixed_high_registers', packaged], check=True)
    typed_rows, _ = compile_fixture(typed, packaged)
    high = typed_rows['fixed_high_registers']
    assert not high['header'][11] & ((1 << 10) | (1 << 14))
    # Output reloads still need their address after earlier results are written.
    addresses = {reg for _, reg, _, flags, _ in high['bindings'] if flags & 16}
    outputs = {reg for _, reg, _, flags, _ in high['bindings'] if flags & 2}
    assert addresses.isdisjoint(outputs)
    assert bytes.fromhex('00c400df00cd00d6') in high['sections']['.text'].data
    assert set(rows) == {'barrier', 'static_key', 'irq_save', 'irq_restore', 'cpuid',
                         'atomic_add', 'flag_output', 'scratch', 'percpu',
                         'alternative', 'msr', 'stack_pointer', 'fixed_scratch',
                         'port_variable', 'port_immediate', 'bit_register',
                         'atomic_or_byte', 'percpu_flags', 'unoptimized',
                         'duplicate_fixed_scratch', 'tied_fixed_scratch',
                         'att_variant', 'intel_variant', 'memory_high',
                         'scratch_output_goto', 'flag_output_goto',
                         'constraint_column_register', 'constraint_column_literal',
                         'constraint_column_range', 'constraint_column_tied',
                         'constraint_column_empty',
                         'high_byte', 'legacy_registers', 'fixed_high_registers',
                         'fixed_high_flag_goto',
                         'fixed_high_registers_intel',
                         'accumulator_choice64', 'accumulator_choice32',
                         'accumulator_pair_low', 'accumulator_pair_high',
                         'accumulator_pair_input', 'wide_general_registers',
                         'native_non_gpr_clobbers', 'native_non_gpr_clobbers_intel',
                         'empty_native_clobbers', 'vector_value', 'vector_value_intel',
                         'vector_words', 'float_value', 'double_value',
                         'fixed_vector_value', 'mmx_value', 'wide_vector_value',
                         'early_vector_value', 'byte_vector_value', 'zmm_value',
                         'evex_value', 'repeated_vector_inputs', 'equivalent_vector_inputs',
                         'x87_abs', 'x87_add', 'x87_generic', 'x87_push',
                         'x87_alias_outputs', 'x87_extended', 'x87_extended_goto',
                         'x87_repeated_extended', 'x87_input_goto', 'indirect_call', 'register_prefix',
                         'vector_register_prefix', 'x87_register_prefix',
                         'modifier_fallback', 'immediate_modifiers', 'immediate_modifiers_intel',
                         'aligned_transfer_goto'}
    text = lambda name: rows[name]['sections']['.text'].data
    assert text('native_non_gpr_clobbers') == bytes.fromhex('660fefc0')
    assert text('native_non_gpr_clobbers_intel') == text('native_non_gpr_clobbers')
    assert rows['native_non_gpr_clobbers']['header'][11:15] == (0, 0, 0, 0)
    assert text('empty_native_clobbers') == b''
    assert rows['empty_native_clobbers']['header'][11:15] == (0, 1, 1, 0)
    assert 'empty_compiler_barrier' not in rows
    assert ordinary['empty_compiler_barrier'] == [(0xb7, 0, 0, 42), (0x95, 0, 0, 0)]
    assert text('vector_value') == text('vector_value_intel')
    assert bytes.fromhex('660fd4c0') in text('vector_value')
    assert bytes.fromhex('660fd4db') in text('fixed_vector_value')
    assert bytes.fromhex('0f57c0') in text('float_value')
    assert bytes.fromhex('660f57c0') in text('double_value')
    assert bytes.fromhex('0fefc0') in text('mmx_value')
    assert bytes.fromhex('f30f6fca660fd4cb') in text('early_vector_value')
    assert len(rows['vector_value']['bindings']) == 5
    assert len(rows['wide_vector_value']['bindings']) == 9
    assert len(rows['byte_vector_value']['bindings']) == 5
    assert len(rows['zmm_value']['bindings']) == 17
    assert len(rows['evex_value']['bindings']) == 5
    assert len(rows['repeated_vector_inputs']['bindings']) == 20
    assert len(text('repeated_vector_inputs')) in (5, 6)  # one MOVD and the source NOP
    assert text('equivalent_vector_inputs') == text('repeated_vector_inputs')
    assert bytes.fromhex('d9e1') in text('x87_abs')
    assert bytes.fromhex('dec1') in text('x87_add')
    assert bytes.fromhex('d8c1') in text('x87_generic')
    assert bytes.fromhex('d9c0') in text('x87_push')
    assert bytes.fromhex('d9eb') in text('x87_alias_outputs')
    assert len(rows['x87_extended_goto']['targets']) == 1
    assert len(rows['x87_input_goto']['targets']) == 1
    assert bytes.fromhex('d9e4') in text('x87_input_goto')  # source FTST
    aligned = rows['aligned_transfer_goto']
    assert len(aligned['targets']) == 1
    assert not aligned['header'][11] & (1 << 10)
    assert aligned['header'][14] == 1 << 12
    # Captures still use their addresses after source outputs have been
    # written. Check the allocation itself, independent of early-clobber flags.
    addresses = {binding[1] for binding in aligned['bindings'] if binding[3] & 16}
    outputs = {binding[1] for binding in aligned['bindings'] if binding[3] & 2}
    assert addresses and outputs and addresses.isdisjoint(outputs)
    indirect = subprocess.run(['llvm-objdump-18', '-d', tmp_path/'indirect_call.o'],
                              check=True, capture_output=True, text=True).stdout
    assert 'callq\t*%' in indirect
    assert rows['indirect_call']['header'][14] == (1 << 10) | (1 << 11)
    for name, register in [('register_prefix', b'rax'),
                           ('vector_register_prefix', b'xmm3'),
                           ('x87_register_prefix', b'st')]:
        expected = b'*%' + register + b' %' + register + b' %' + register + b'\0'
        assert rows[name]['sections']['.rodata.prefix'].data == expected
    for name, value in [('immediate_modifiers', b'$37'), ('immediate_modifiers_intel', b'37')]:
        assert rows[name]['sections']['.rodata.modifiers'].data == b' '.join([value] * 9) + b'\0'
    for name in ('constraint_column_register', 'constraint_column_range'):
        # An invalid immediate in the first column selects the second column
        # for the output too: x86 DX is BPF R3, not the first column's AX/R0.
        assert rows[name]['bindings'][0][1] == 3
    assert rows['constraint_column_literal']['bindings'][0][1] == 0
    assert len(rows['constraint_column_literal']['bindings']) == 1
    assert text('constraint_column_literal') == bytes.fromhex('48c7c011000000')
    assert rows['constraint_column_tied']['bindings'][0][1] == 0
    assert rows['constraint_column_tied']['bindings'][1][1] == 0
    assert text('constraint_column_empty') == b''
    assert [binding[1] for binding in rows['constraint_column_empty']['bindings']] == [0, 0]
    for name, register in [('accumulator_choice64', 3), ('accumulator_choice32', 0)]:
        assert len(rows[name]['bindings']) == 2
        assert all(binding[1] == register for binding in rows[name]['bindings'])
    for name in ('accumulator_pair_low', 'accumulator_pair_high'):
        # Returning only the high word must not swap the pair during RA.
        assert [binding[:4] for binding in rows[name]['bindings'][:2]] == [
            (0, 0, 64, 34), (0, 3, 64, 34)]
        assert rows[name]['header'][12:14] == (9, 5)
    assert [binding[:4] for binding in rows['accumulator_pair_input']['bindings']] == [
        (0, 0, 64, 39), (0, 3, 64, 39), (1, 0, 64, 5), (1, 3, 64, 5)]
    group = rows['wide_general_registers']['bindings']
    assert [binding[0] for binding in group] == [0, 0, 1, 1]
    assert all(binding[2] == 64 for binding in group)
    assert group[0][1] == group[2][1] and group[1][1] == group[3][1]
    assert group[0][1] != group[1][1]
    for name, permitted in [('high_byte', {0, 3, 4, 6}),
                            ('legacy_registers', {0, 1, 2, 3, 4, 6})]:
        assert len(rows[name]['bindings']) == 2
        assert all(binding[1] in permitted for binding in rows[name]['bindings'])
    # Explicit high and low aliases stay independent, even with all four
    # legacy register groups occupied at once. These are the source ADDs.
    assert bytes.fromhex('00c400df00cd00d6') in text('fixed_high_registers')
    assert text('fixed_high_registers_intel') == text('fixed_high_registers')
    # Capture both results on the fallthrough and the taken asm-goto exit.
    assert text('fixed_high_flag_goto').count(bytes.fromhex('8865f8')) == 2
    assert text('fixed_high_flag_goto').count(bytes.fromhex('0f95')) == 2
    assert len(rows['fixed_high_flag_goto']['targets']) == 1
    assert len(rows['fixed_high_flag_goto']['sections']['.rela.text'].data) == 24
    for name, capture in [('scratch_output_goto', '4c89d8'),
                          ('flag_output_goto', '0f92c00fb6c0')]:
        assert text(name).count(bytes.fromhex(capture)) == 2
        assert len(rows[name]['targets']) == 1
        # The source jump reaches a local capture block. Only its outgoing
        # jump remains relocated to the BPF target, after capturing outputs.
        assert len(rows[name]['sections']['.rela.text'].data) == 24
        assert text(name).endswith(bytes.fromhex('e900000000'))
    assert text('memory_high') == bytes.fromhex('488b4708')
    assert text('barrier') == bytes.fromhex('0faef0')
    assert text('unoptimized') == bytes.fromhex('0faef0')
    for name in ('narrow_callee', 'prepared_narrow_callee'):
        assert name not in rows
        assert any(op in (0x54, 0x57) and imm == 255
                   for op, regs, off, imm in ordinary[name])
    assert 'existing_bpf_inline' not in rows
    assert (0xb7, 0, 0, 7) in ordinary['existing_bpf_inline']
    assert 'existing_bpf_escape' not in rows
    assert (0xe5, 0, 1, 0) in ordinary['existing_bpf_escape']
    assert 'existing_bpf_r8' not in rows
    assert any(op == 0xbf and regs >> 4 == 8
               for op, regs, off, imm in ordinary['existing_bpf_r8'])
    assert text('static_key') == bytes.fromhex('0f1f440000')
    assert text('cpuid') == bytes.fromhex('0fa2')
    assert text('msr') == bytes.fromhex('0f32')
    assert text('irq_save') == bytes.fromhex('9c58fa')
    assert text('irq_restore') == bytes.fromhex('579d')
    assert text('atomic_add') == bytes.fromhex('f00fc107')
    assert text('percpu') == bytes.fromhex('658b07')
    assert text('alternative') == bytes.fromhex('909090')
    assert text('scratch') == bytes.fromhex('49c7c307000000')
    assert text('flag_output') == bytes.fromhex('480fbae7010f92c00fb6c0')
    assert text('stack_pointer') == b''
    assert text('fixed_scratch') == bytes.fromhex('4989fb49ffc34c89d8')
    assert text('duplicate_fixed_scratch') == text('fixed_scratch')
    assert text('tied_fixed_scratch') == bytes.fromhex('4989c349ffc34c89d8')
    assert text('att_variant') == text('intel_variant') == bytes.fromhex('4889f8')
    assert text('port_variable') == bytes.fromhex('ec')
    assert text('port_immediate') == bytes.fromhex('e480')
    assert bytes.fromhex('0fa3') in text('bit_register')  # Ir chooses a register for 64
    assert text('atomic_or_byte') == bytes.fromhex('f0800f01')
    assert text('percpu_flags') == bytes.fromhex('65ff0f0f94c00fb6c0')
    assert rows['fixed_scratch']['header'][14] == 1 << 11
    assert rows['cpuid']['header'][11:15] == (0x11, 0x59, 0xf, 0)
    assert [r[:4] for r in rows['cpuid']['bindings']] == [
        (0, 0, 32, 39), (1, 6, 32, 34), (2, 4, 32, 39),
        (3, 3, 32, 34), (4, 0, 32, 5), (5, 4, 32, 5)]
    assert rows['scratch']['header'][11:15] == (0, 0, 1 << 11, 1 << 11)
    assert rows['stack_pointer']['header'][12] == 1 << 11
    key = rows['static_key']
    assert len(key['targets']) == 1
    target = key['slot'] + 1 + key['targets'][0][1]
    assert key['code'][target] == (0xb7, 0, 0, 1)
    assert len(key['sections']['__jump_table'].data) == 16
    native = key['object']
    assert '__bpf_native_goto_0' in {native.symbol_name(s) for s in native.symbols}
    assert '.rela__jump_table' in key['sections']
    alt = rows['alternative']['sections']
    assert len(alt['.altinstructions'].data) == 14
    assert alt['.altinstr_replacement'].data == bytes.fromhex('0faee8')
    assert '.rela.altinstructions' in alt
    assert len(rows['msr']['sections']['__ex_table'].data) == 12
    assert '.rela__ex_table' in rows['msr']['sections']


@pytest.mark.parametrize('binding', ['address', 'function', 'plain'])
@pytest.mark.parametrize('offset', [0, 17, -9])
def test_native_symbolic_operands_keep_their_native_binding(tmp_path, binding, offset):
    source = tmp_path / 'native-binding.ll'
    metadata = ''
    if binding == 'function':
        declaration = 'declare !ebpfos.native.entry !0 void @compiler_alias()'
        metadata = '!0 = !{!"source", !"native___literal.123", i32 0, i32 0}'
    elif binding == 'address':
        declaration = '@compiler_alias = external global i8, section ".ksyms", !dbg !0'
        metadata = '''
!llvm.dbg.cu = !{!2}
!llvm.module.flags = !{!7}
!0 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression())
!1 = distinct !DIGlobalVariable(name: "compiler_alias", scope: !2, file: !3, type: !4, isLocal: false, isDefinition: false, annotations: !5)
!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "native binding control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!3 = !DIFile(filename: "binding.c", directory: "/")
!4 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!5 = !{!6}
!6 = !{!"btf_decl_tag", !"ksym:name:native___literal.123"}
!7 = !{i32 2, !"Debug Info Version", i32 3}
'''
    else:
        declaration = '@compiler_alias = external global i8'
    source.write_text('''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
''' + declaration + f'''
define void @binding() {{
 call void asm sideeffect ".pushsection .rodata.binding,\\22a\\22; .quad ${{0:c}}; .popsection", "i"(ptr getelementptr(i8, ptr @compiler_alias, i64 {offset}))
 ret void
}}
''' + metadata + '\n')
    rows, _ = compile_fixture(tmp_path, source)
    native = rows['binding']['object']
    expected = 'compiler_alias' if binding == 'plain' else 'native___literal.123'
    undefined = {native.symbol_name(symbol) for symbol in native.symbols if symbol[3] == 0}
    assert expected in undefined
    if binding != 'plain':
        assert 'compiler_alias' not in undefined
    relocation = next(section for section in native.sections if section.name == '.rela.rodata.binding')
    assert struct.unpack('<QQq', relocation.data)[2] == offset
