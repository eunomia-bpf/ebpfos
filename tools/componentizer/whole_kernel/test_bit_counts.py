"""The upstream BPF target expands every scalar zero-count form."""
import os
import re
import subprocess

import pytest


@pytest.mark.parametrize('cpu', ['v3', 'v4'])
def test_bit_counts(tmp_path, cpu):
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the upstream BPF target under test')
    declarations, functions = [], []
    for width in [32, 64]:
        declarations.append(f'declare i{width} @llvm.ctpop.i{width}(i{width})')
        functions.append(f'''define i{width} @pop_{width}(i{width} %value) {{
  %count = call i{width} @llvm.ctpop.i{width}(i{width} %value)
  ret i{width} %count
}}''')
        for operation in ['ctlz', 'cttz']:
            declarations.append(f'declare i{width} @llvm.{operation}.i{width}(i{width}, i1 immarg)')
            for zero_undef in ['false', 'true']:
                name = f'{operation}_{width}_{zero_undef}'
                functions.append(f'''define i{width} @{name}(i{width} %value) {{
  %count = call i{width} @llvm.{operation}.i{width}(i{width} %value, i1 {zero_undef})
  ret i{width} %count
}}''')
    source, obj = tmp_path / 'counts.ll', tmp_path / 'counts.o'
    source.write_text('target triple = "bpf"\n'
        'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n' +
        '\n'.join(declarations + functions) + '\n')
    subprocess.run([codegen, '-mcpu=' + cpu, source, '-o', obj], check=True)
    disassembly = subprocess.check_output(['llvm-objdump-18', '-d', obj], text=True)
    assert len(re.findall(r'<(?:ctlz|cttz)_(?:32|64)_(?:false|true)>:', disassembly)) == 8
    assert len(re.findall(r'<pop_(?:32|64)>:', disassembly)) == 2
    assert not re.search(r'\bcall\b', disassembly)
