"""Borrowed native argument lists retain their complete source layout."""
import subprocess
from pathlib import Path

from tests.toolchain import build


def test_borrowed_native_va_lists(tmp_path):
    source = tmp_path / 'source.bc'
    result = tmp_path / 'lowered.ll'
    fixture = Path(__file__).with_name('native_va_list_fixture.c')
    subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', fixture,
                    '-o', source], check=True)
    before = subprocess.check_output(['llvm-dis-18', source, '-o', '-'], text=True)
    assert 'call void @llvm.va_copy' in before and 'call void @llvm.va_end' in before
    plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                    '-passes=p-x86-lower,verify', source, '-S', '-o', result], check=True)
    after = result.read_text()
    assert 'call void @llvm.va_copy' not in after
    assert 'call void @llvm.va_end' not in after
    assert 'i64 24, i1 false' in after


def test_native_va_start_reaches_backend(tmp_path):
    source = tmp_path / 'variadic.c'
    source.write_text('''#include <stdarg.h>
    long variadic(int n, ...) {
      va_list args; va_start(args, n);
      long value = va_arg(args, long); va_end(args); return value;
    }
    ''')
    original, result = tmp_path / 'original.bc', tmp_path / 'lowered.ll'
    subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', source,
                    '-o', original], check=True)
    plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                    '-passes=p-x86-lower,verify', original, '-S', '-o', result], check=True)
    assert 'call void @llvm.va_start' in result.read_text()


def test_win64_va_copy_keeps_its_source_abi(tmp_path):
    source, result = tmp_path / 'win64.ll', tmp_path / 'lowered.ll'
    source.write_text('''target triple = "x86_64-pc-linux-gnu"
    declare void @llvm.va_copy(ptr, ptr)
    define win64cc void @copy(ptr %dst, ptr %src) {
      call void @llvm.va_copy(ptr %dst, ptr %src)
      ret void
    }
    ''')
    plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                    '-passes=p-x86-lower,verify', source, '-S', '-o', result], check=True)
    assert 'call void @llvm.va_copy' in result.read_text()
