"""Identical compiler plugins must not invalidate every native Kbuild input."""
import subprocess
import sys

from tools.aot.build import compile_pass


def test_plugin_publication_preserves_unchanged_dependency_and_replaces_changed_code(tmp_path):
    source, output = tmp_path/'pass.cpp', tmp_path/'pass.so'
    source.write_text('extern "C" int answer() { return 7; }\n')
    assert compile_pass(source, output)
    stamp = output.stat().st_mtime_ns
    before = output.read_bytes()
    assert not compile_pass(source, output)
    assert output.stat().st_mtime_ns == stamp and output.read_bytes() == before
    source.write_text('extern "C" int answer() { return 13; }\n')
    assert compile_pass(source, output)
    assert output.read_bytes() != before
    actual = subprocess.check_output([sys.executable, '-c',
        'import ctypes,sys; print(ctypes.CDLL(sys.argv[1]).answer())', str(output)], text=True)
    assert actual.strip() == '13'
