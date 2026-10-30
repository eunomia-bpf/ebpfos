"""An address-only binding does not require a typed allocation-size proof."""
import json
import os
import re
import subprocess

import pytest
from tests.toolchain import build


@pytest.mark.parametrize('scope', ['file', 'function'])
def test_untyped_static_symbol_uses_native_address(tmp_path, scope):
    def run(*args, **kwargs):
        return subprocess.check_output(list(map(str, args)), **kwargs)
    declaration = 'static volatile unsigned long value __asm__("original.llvm.91") = 17;'
    source = tmp_path/'source.c'
    source.write_text((declaration if scope == 'file' else '') +
        'unsigned long read_value(void){'+(declaration if scope == 'function' else '')+
        'return value;} int main(void){return read_value()!=17;}')
    image = tmp_path/'image'
    run('clang-18', '-O0', '-g', '-gdwarf-5', '-no-pie', source, '-o', image)
    text = run('clang-18', '-O0', '-g', '-gdwarf-5', '-emit-llvm', '-S', source, '-o', '-', text=True)
    text = text.replace('@original.llvm.91', '@source.llvm.37')
    # A representation mismatch cannot grant typed bounds, but neither can
    # it prevent an ordinary relocation from naming the original allocation.
    text, changed = re.subn(r'(@source.llvm.37 = internal global )i64 17', r'\1i32 17', text)
    assert changed == 1
    initial = tmp_path/'source.ll'
    initial.write_text(text)
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    output = tmp_path/'bound.bc'
    rows = json.loads(run('opt-18', '-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify', initial, '-o', output,
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(image)}))['bindings']
    assert any(row.get('symbol') == 'original.llvm.91' and
        row.get('source_symbol') == 'source.llvm.37' and
        row['status'] == 'native symbol relocation' for row in rows)
    bound = run('llvm-dis-18', output, '-o', '-', text=True)
    assert '@original.llvm.91 = external global i32, section ".ksyms"' in bound
    projected = tmp_path/'projected.ll'
    projected.write_text(bound.replace('@original.llvm.91', '@source.llvm.37'))
    run('llvm-diff-18', initial, projected, 'read_value')
    run('llc-18', '-march=bpf', '-filetype=obj', output, '-o', tmp_path/'program.o')
    relocs = run('llvm-readelf-18', '-r', tmp_path/'program.o', text=True)
    assert 'original.llvm.91' in relocs
