"""Forward enum declarations emit loadable BTF without changing definitions."""
import os
import subprocess

import pytest

from tests.toolchain import build


def test_forward_enum_and_complete_sizes(tmp_path):
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the upstream BPF target under test')
    source = tmp_path/'enums.c'
    source.write_text('''
    enum pending;
    enum compact { SMALL=1 };
    enum wide { LARGE=1ULL<<40 };
    struct fixture { enum pending *pointer; enum compact byte; enum wide wide; };
    int target(struct fixture *x) {
      return x->pointer != 0 && x->byte == SMALL && x->wide == LARGE;
    }
    ''')
    ir, output = tmp_path/'enums.bc', tmp_path/'enums.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-fshort-enums',
                    '-emit-llvm', '-c', source, '-o', ir], check=True)
    subprocess.run([codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', ir,
                    '-o', output], check=True)
    subprocess.run([build('whole_kernel/enum_btf_test.cpp'), output], check=True)
