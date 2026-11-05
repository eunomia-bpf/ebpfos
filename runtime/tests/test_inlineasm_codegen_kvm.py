"""Real KVM comparison of compiler-produced native sequences with shared C."""
from pathlib import Path

import pytest

from tools.componentizer.whole_kernel.native_sequence_kvm import run


@pytest.mark.guest
def test_inlineasm_codegen(request, *, inputs=None):
    if not inputs:
        pytest.skip('set INLINEASM_KVM_INPUTS to the prepared C fixture')
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    run(Path(inputs), image, output / 'inlineasm-codegen',
        Path(__file__).resolve().parents[2] / 'experiments/p-compiler/c6/aot-results.csv')


@pytest.mark.guest
def test_inlineasm_codegen_aot(request, *, inputs=None, module=None):
    if not inputs or not module:
        pytest.skip('set INLINEASM_KVM_INPUTS and INLINEASM_AOT_MODULE to the prepared source controls')
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    run(Path(inputs), image, output / 'inlineasm-codegen-aot',
        Path(__file__).resolve().parents[2] / 'experiments/p-compiler/c6/aot-results.csv',
        aot=Path(module))
