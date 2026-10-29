"""Only function symbols are direct callees; data addresses remain callx."""
import os
from pathlib import Path
import re
import subprocess
import pytest


def test_native_data_address_call_stays_indirect(tmp_path):
    codegen=os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the modified upstream BPF target')
    source=tmp_path/'calls.ll';obj=tmp_path/'calls.o'
    source.write_text('''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
@data = external global [0 x i8]
declare i64 @native(i64)
define i64 @data_call(i64 %x) {
 %v = call i64 @data(i64 %x)
 ret i64 %v
}
define i64 @native_call(i64 %x) {
 %v = call i64 @native(i64 %x)
 ret i64 %v
}
define i64 @interior_call(i64 %x) {
 %p = getelementptr i8, ptr @native, i64 8
 %v = call i64 %p(i64 %x)
 ret i64 %v
}
''')
    subprocess.run([codegen,str(source),'-o',str(obj)],check=True,capture_output=True)
    def assembly(symbol):
        return subprocess.check_output(['llvm-objdump-18','-dr','--disassemble-symbols='+symbol,obj],text=True)
    assert 'callx' in assembly('data_call')
    assert 'callx' in assembly('interior_call')
    direct=assembly('native_call')
    assert 'callx' not in direct and re.search(r'\bcall\s',direct)
