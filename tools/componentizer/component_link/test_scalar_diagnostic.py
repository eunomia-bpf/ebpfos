"""The scalar-signature diagnostic must leave real pointer code compilable."""
import subprocess
from tests.toolchain import build


def test_scalar_diagnostic(tmp_path):
    linker = build('component_link/link.cpp', companions=('../ownership/btf_model.cpp',))
    source = tmp_path/'source.c'
    source.write_text('long pointed(long *p) { return *p; }\n'
                      'long scalar(long n) { return n + 1; }\n')
    members = tmp_path/'members'
    members.write_text('pointed\nscalar\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                    '-c', str(source), '-o', str(tmp_path/'source.bc')], check=True)
    results = []
    for mode, flags in [('default', []), ('diagnostic', ['--scalar-diagnostic'])]:
        command = [str(linker), '--input', str(tmp_path/'source.bc'),
                   '--members', str(members), '--out', str(tmp_path/(mode+'.bc')),
                   '--graph', str(tmp_path/(mode+'.tsv')), *flags]
        result = subprocess.run(command, capture_output=True)
        (tmp_path/(mode+'.log')).write_bytes(result.stdout+result.stderr)
        result.check_returncode()
        results.append(result)
        subprocess.run(['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj',
                        str(tmp_path/(mode+'.bc')), '-o', str(tmp_path/(mode+'.o'))],
                       check=True)
    assert b'non-scalar source signature: pointed' in results[1].stderr
    for suffix in ['.bc', '.tsv', '.o']:
        assert (tmp_path/('default'+suffix)).read_bytes() == (tmp_path/('diagnostic'+suffix)).read_bytes()
