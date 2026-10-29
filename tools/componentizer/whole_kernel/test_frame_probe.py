"""Production architecture lowering selects existing frame KOperations."""
import os
from pathlib import Path
import subprocess

from tests.toolchain import build


def test_frame_probe_lowering(tmp_path):
    bindings = build('idioms/test_koperation_bindings.cpp')
    btf = tmp_path / 'image.btf'
    subprocess.run([bindings, btf], check=True, capture_output=True)
    source = tmp_path / 'frames.c'
    source.write_text('unsigned long frame(void){return (unsigned long)__builtin_frame_address(0);}'
                      'unsigned long caller(void){return (unsigned long)__builtin_return_address(0);}'
                      'unsigned long deep(void){return (unsigned long)__builtin_return_address(1);}')
    ir = tmp_path / 'source.ll'
    subprocess.run(['clang-18', '-O2', '-g', '-S', '-emit-llvm', source, '-o', ir], check=True)
    plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    for supplied in [False, True]:
        current = tmp_path / ('supplied.ll' if supplied else 'automatic.ll')
        current.write_text(ir.read_text() + ('\n!ebpfos.koperation.bindings = !{}\n' if supplied else ''))
        result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=p-x86-lower,verify', current, '-S', '-o', '-'], check=True,
            capture_output=True, text=True, env={**os.environ, 'EBPFOS_TYPE_BTF': str(btf)})
        text = result.stdout
        assert text.count('call ptr @llvm.returnaddress') == (2 if supplied else 1)
        assert ('call ptr @llvm.frameaddress' in text) == supplied
        assert ('!ebpfos.koperation.func' in text) != supplied
