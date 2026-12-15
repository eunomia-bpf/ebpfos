"""A deep verifier walk must preserve ancestor stack bounds checks."""
import gzip
from pathlib import Path
import subprocess

import pytest

from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_liveness_depth(request, tmp_path, *, check=None):
    if check is None:
        library = libbpf()
        check = tmp_path / 'check'
        subprocess.run([
            'cc', '-O2', '-static', '-I' + str(library.parent.parent / 'uapi'),
            '-I' + str(ROOT / 'kernel/tools/lib'), Path(__file__).with_name('liveness_depth_check.c'),
            library, '-lelf', '-lz', '-lzstd', '-o', check,
        ], check=True)
    output = request.config.getoption('--guest-results')
    guest(tmp_path, output, request.config.getoption('--kernel-image'),
          {'check': Path(check)},
          '/check > /output/check.stdout 2> /output/check.stderr\n',
          'liveness-depth', memory_mib=2048, timeout_seconds=120,
          retire_staging=True)

    def read(name):
        return gzip.decompress((output/'liveness-depth'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0', read('check.stderr')
    assert read('check.stdout').splitlines() == [
        'initialized_verified_return_48', 'out_of_bounds_rejected']
    assert 'invalid' in read('out_of_bounds.log') and 'stack' in read('out_of_bounds.log')
