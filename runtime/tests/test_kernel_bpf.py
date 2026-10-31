"""Exercise the shared BPF workload and its kernel-call error boundary."""
from pathlib import Path
import subprocess

import pytest

from tools.kvm_guest import run_test as run


def build_probe(tmp_path, *, deny_bpf=False):
    root = Path(__file__).resolve().parents[2]
    binary = tmp_path/'probe'
    command = ['cc', '-static', '-O2', '-Wall', '-Wextra', '-Werror', '-pthread',
               '-D__EXPORTED_HEADERS__',
               str(root/'runtime/measure/native_subsystems.c')]
    if deny_bpf:
        source = tmp_path/'deny.c'
        source.write_text('''#include <errno.h>
#include <sys/syscall.h>
#include <unistd.h>
long __wrap_syscall(long number, ...) {
    if (number != SYS_bpf) _exit(99);
    errno = EPERM;
    return -1;
}
''')
        command += [str(source), '-Wl,--wrap=syscall']
    result = subprocess.run([*command, '-o', str(binary)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return binary


def test_bpf_workload_dispatches_to_syscall_and_retains_its_error(tmp_path):
    # Deny at the host syscall boundary without simulating a verifier.
    binary = build_probe(tmp_path, deny_bpf=True)
    result = subprocess.run([binary, 'bpf'], capture_output=True, text=True)
    assert result.returncode == 2
    assert result.stdout == ''
    assert 'BPF map create: errno=1' in result.stderr
    unknown = subprocess.run([binary, 'unknown'], capture_output=True, text=True)
    assert unknown.returncode == 2
    assert unknown.stderr == 'unknown workload: unknown\n'


@pytest.mark.guest
def test_kernel_bpf(request, tmp_path):
    binary = build_probe(tmp_path)
    output = run(request, tmp_path, {'probe': binary}, '/bin/probe bpf unix-stream')
    for group in ('bpf-maps', 'bpf-programs', 'bpf-map-programs', 'unix-stream-descriptors'):
        assert 'native-subsystems,'+group+',' in output
