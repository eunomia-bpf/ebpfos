"""Compare the trusted native-sequence JIT with native x86 code in KVM."""
from pathlib import Path

import pytest

from tools.aot.native_sequence_probe import run


@pytest.mark.guest
def test_native_sequence_jit(request, *, supplied=None):
    if not supplied:
        pytest.skip('set ASMJIT_INPUTS to the prepared native-sequence fixture')
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    run(Path(supplied), Path(image), output / 'native-sequence')
