"""Upstream may_goto verifier and JIT tests in the selected guest kernel."""
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import kernel_headers
from tools.kvm_guest import run_test as run


@pytest.mark.guest
@pytest.mark.parametrize('source,marker', [
    ('probe_may_goto_loop.c', 'MAY_GOTO_LOOP_PROBE_DONE'),
    ('probe_may_goto.c', 'MAY_GOTO_BOUND_PROBE_PASS'),
])
def test_may_goto(request, tmp_path, source, marker):
    root = Path(__file__).resolve().parents[2]
    binary = tmp_path / 'probe'
    headers = kernel_headers(tmp_path / 'include', 'uapi/linux/bpf.h') / 'uapi'
    subprocess.run(['cc', '-Os', '-nostdlib', '-static', '-Wall', '-Wextra', '-Werror',
                    '-D__EXPORTED_HEADERS__', '-include',
                    str(root / 'kernel/tools/include/nolibc/nolibc.h'),
                    '-I' + str(headers),
                    str(Path(__file__).parent / source), '-lgcc', '-o', str(binary)],
                   check=True, capture_output=True)
    assert marker in run(request, tmp_path, {'probe': binary}, '/bin/probe')
