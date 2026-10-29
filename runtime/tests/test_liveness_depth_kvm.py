"""A deep verifier walk must preserve ancestor stack bounds checks."""
import gzip
import os
from pathlib import Path

import pytest

from tools.kvm_guest import guest


@pytest.mark.guest
def test_liveness_depth(request, tmp_path):
    check = os.environ.get('EBPFOS_LIVENESS_DEPTH_CHECK')
    if not check:
        pytest.skip('set EBPFOS_LIVENESS_DEPTH_CHECK to the compiled controller')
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
