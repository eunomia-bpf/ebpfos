"""Equivalent source expressions may share an explicitly fixed register."""
import os
from pathlib import Path
import struct
import subprocess

import pytest
from tools.aot.elf import ELF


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
