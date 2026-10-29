"""Constant pointer joins preserve a single native allocation's full bound."""
import subprocess

import pytest
from tests.toolchain import build


def gep(offset):
    return f"getelementptr (i8, ptr @payload, i64 {offset})"


@pytest.mark.parametrize('case,expected', [
    ('phi', True), ('select', True), ('nested', True), ('whole', True),
    ('other', False), ('null', False), ('dynamic', False),
    ('overrun', False), ('wide', False), ('escape', False), ('cycle', False),
])
def test_flexible_kernel_uses(tmp_path, case, expected):
    first, second = gep(0), gep(16)
    if case == 'other':
        second = '@other'
    if case == 'null':
        second = 'null'
    if case == 'overrun':
        second = gep(24)
    if case == 'whole':
        second = first
    if case in ('select', 'nested', 'dynamic'):
        code = f'%p = select i1 %condition, ptr {first}, ptr {second}\n'
        if case == 'nested':
            code = f'%a = select i1 %condition, ptr {gep(0)}, ptr {gep(8)}\n'
            code += '%b = getelementptr i8, ptr %a, i64 8\n'
            code += f'%p = select i1 %condition, ptr %b, ptr {gep(0)}\n'
        if case == 'dynamic':
            code += '%q = getelementptr i8, ptr %p, i64 %index\n'
    elif case == 'cycle':
        code = 'br label %loop\nloop:\n%p = phi ptr [@payload, %entry], [%p, %loop]\n'
        code += 'br i1 %condition, label %loop, label %done\ndone:\n'
    else:
        code = 'br i1 %condition, label %a, label %b\na:\nbr label %join\nb:\nbr label %join\njoin:\n'
        code += f'%p = phi ptr [{first}, %a], [{second}, %b]\n'
    if case in ('escape', 'whole'):
        code += 'call void @sink(ptr %p)\nret i64 0\n'
    elif case == 'wide':
        code += '%value = load i128, ptr %p, align 1\n%result = trunc i128 %value to i64\nret i64 %result\n'
    else:
        code += f"%value = load i64, ptr {'%q' if case == 'dynamic' else '%p'}, align 1\nret i64 %value\n"
    source = tmp_path / 'source.ll'
    source.write_text('target datalayout = "e-p:64:64"\n@payload = external global [24 x i8]\n'
        '@other = external global [24 x i8]\ndeclare void @sink(ptr)\n'
        'define i64 @observe(i1 %condition, i64 %index) {\nentry:\n' + code + '}\n')
    result = subprocess.run([build('native_set/test_flexible_kernel_uses.cpp'), source, '24'],
        capture_output=True, text=True, check=True)
    assert result.stdout.strip() == ('accepted' if expected else 'refused')
