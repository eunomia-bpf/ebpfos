"""Keep actual native call contract failures distinct from target permission."""
from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure


def test_native_call_contract_failure():
    diagnostic = 'native function read_span requires a complete memory contract'
    raw = ('4: (b7) r2 = 2\n5: (85) call read_span#61200\n' + diagnostic +
           '\nprocessed 6 insns (limit 32000000)\n')
    assert verifier_failure(raw) == (diagnostic, 5)
    assert classify(diagnostic) == 'native_call_contract'
    assert classify('calling kernel function read_span is not allowed') == 'native_call_permission'


def test_native_reference_requires_an_effect_contract():
    diagnostic = 'native prototype cannot transfer a modeled reference'
    assert verifier_failure('3: (85) call task_reader#61100\n' + diagnostic) == (diagnostic, 3)
    assert classify(diagnostic) == 'ownership'


def test_native_effects_cannot_hide_behind_a_global_call():
    diagnostic = 'global function bridge cannot call native code with modeled resources held'
    raw = '6: (85) call pc+12\nFunc#1 is safe for any args\n' + diagnostic
    assert verifier_failure(raw) == (diagnostic, 6)
    assert classify(diagnostic) == 'native_call_context'
