"""Real KVM comparison of compiler-produced native sequences with shared C."""
import os
from pathlib import Path

import pytest

from tools.componentizer.whole_kernel.native_sequence_kvm import run


@pytest.mark.guest
def test_inlineasm_codegen(request):
    inputs = os.environ.get('INLINEASM_KVM_INPUTS')
    if not inputs:
        pytest.skip('set INLINEASM_KVM_INPUTS to the prepared C fixture')
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    run(Path(inputs), image, output / 'inlineasm-codegen',
        Path(__file__).resolve().parents[2] / 'experiments/p-compiler/c6/results.csv')
