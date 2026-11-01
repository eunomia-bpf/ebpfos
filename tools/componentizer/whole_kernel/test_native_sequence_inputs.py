"""Equivalent source expressions may share an explicitly fixed register."""
import os
from pathlib import Path
import struct
import subprocess

import pytest
from tools.aot.elf import ELF
from tools.aot.frames import frames


def test_equivalent_fixed_scratch_inputs(tmp_path):
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    source, output = tmp_path / 'source.ll', tmp_path / 'program.o'
    source.write_text('''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
define i64 @equivalent_fixed_scratch(i64 %value) noinline optnone {
 %same=add i64 %value,0
 %v=call i64 asm sideeffect "incq $0", "={r11},{r11},{r11},~{flags}"(i64 %value,i64 %same)
 ret i64 %v
}
''')
    subprocess.run([compiler, source, '-o', output], check=True)
    obj = ELF(output, machine=247)
    records = next(s.data for s in obj.sections if s.name == '.bpf.native')
    assert struct.unpack_from('<I', records)[0] == 0x3151534e
    assert struct.unpack_from('<H', records, 46)[0] == 1 << 11


def test_compiler_stack_contract(tmp_path):
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    for alignment in (2, 8, 32):
        folder = tmp_path/str(alignment)
        folder.mkdir()
        source, ir, output = folder/'aligned.c', folder/'aligned.bc', folder/'aligned.o'
        source.write_text(f'''unsigned long aligned(void *context) {{
 struct __attribute__((packed, aligned({alignment}))) {{unsigned long value;}} local = {{*(unsigned long *)context}};
 asm volatile("incq %0" : "+m"(local.value) : : "cc");
 return local.value;
}}
''')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                        '-c', source, '-o', ir], check=True)
        subprocess.run([compiler, '-stack-size-section', ir, '-o', output], check=True)
        image = ELF(output, machine=247)
        btf = next(section.data for section in image.sections if section.name == '.BTF')
        # Native entry reserves ABI save slots even for ordinary/packed locals.
        tag = f'bpf:stack-args:0:0:{frames(output)["aligned"]}:{max(8, alignment)}'.encode() + b'\0'
        assert tag in btf
        native = next(section.data for section in image.sections if section.name == '.bpf.native')
        # Every local address must use an allocated carrier, independent of
        # the JIT's BPF-frame register and the source object's alignment.
        assert not struct.unpack_from('<H', native, 40)[0] & ((1 << 10) | (1 << 14))


def test_explicit_alignstack_contract(tmp_path):
    from tools.componentizer.whole_kernel.native_sequence_kvm import retarget

    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the C6 LLVM BPF target')
    source = Path(__file__).resolve().parents[3] / 'runtime/tests/fixtures/inlineasm_alignstack.ll'
    ir, output = tmp_path/'aligned.bc', tmp_path/'aligned.o'
    retarget(source, ir, tmp_path)
    subprocess.run([compiler, '-stack-size-section', ir, '-o', output], check=True)
    image = ELF(output, machine=247)
    btf = next(section.data for section in image.sections if section.name == '.BTF')
    tag = f'bpf:stack-args:0:0:{frames(output)["inlineasm_case_alignstack"]}:32'.encode() + b'\0'
    assert tag in btf
    native = next(section.data for section in image.sections if section.name == '.bpf.native')
    assert struct.unpack_from('<I', native, 12)[0] & 8
    assert not struct.unpack_from('<H', native, 40)[0] & (1 << 10)
