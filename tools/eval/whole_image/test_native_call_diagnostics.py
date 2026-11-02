"""Keep actual native call contract failures distinct from target permission."""
from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure


def test_native_call_contract_failure():
    diagnostic = 'native function read_span requires a complete memory contract'
    raw = ('4: (b7) r2 = 2\n5: (85) call read_span#61200\n' + diagnostic +
           '\nprocessed 6 insns (limit 32000000)\n')
    assert verifier_failure(raw) == (diagnostic, 5)
    assert classify(diagnostic) == 'native_call_contract'
    assert classify('calling kernel function read_span is not allowed') == 'native_call_permission'

    for diagnostic, category in [
        ('Boolean result is not zero or one', 'return_abi'),
        ('R3 native input has only its low 32 bits initialized', 'native_argument_width'),
        ('R2 native input has only its low 16 bits initialized', 'native_argument_width'),
        ('kernel global store requires a fixed scalar span', 'memory_bounds'),
        ('kernel global store lacks source authority: write:kernel_global:cell:0:1', 'field_authority'),
        ("struct declared_record doesn't have field at offset 13", 'btf_metadata'),
    ]:
        raw = ('native function read_span requires a complete memory contract\n'
               '7: (85) call pc+2\n' + diagnostic + '\nverification time 99 usec\n')
        assert verifier_failure(raw) == (diagnostic, 7)
        assert classify(diagnostic) == category


def test_native_reference_requires_an_effect_contract():
    diagnostic = 'native prototype cannot transfer a modeled reference'
    assert verifier_failure('3: (85) call task_reader#61100\n' + diagnostic) == (diagnostic, 3)
    assert classify(diagnostic) == 'ownership'


def test_native_effects_cannot_hide_behind_a_global_call():
    diagnostic = 'global function bridge cannot call native code with modeled resources held'
    raw = '6: (85) call pc+12\nFunc#1 is safe for any args\n' + diagnostic
    assert verifier_failure(raw) == (diagnostic, 6)
    assert classify(diagnostic) == 'native_call_context'


def test_indirect_native_call_has_a_terminal_diagnostic():
    # Real perf_log_throttle rejection from the class replay: optional direct
    # call notes precede the callx failure, and statistics follow it.
    for diagnostic in (
        'callx requires a non-NULL trusted BTF function pointer',
        'callx requires a non-NULL function pointer loaded from a trusted BTF field',
    ):
        raw = ('native function perf_output_begin requires a complete memory contract\n'
               '5: (79) r1 = *(u64 *)(r6 +1008)\n6: (8d) callx r1\n' + diagnostic +
               '\nverification time 3698 usec\nprocessed 6 insns (limit 32000000)\n')
        assert verifier_failure(raw) == (diagnostic, 6)
        assert classify(diagnostic) == 'btf_metadata'


def test_entry_validation_banner_cannot_explain_a_silent_refusal():
    for name in ('format_decode', 'bpf_arch_text_invalidate'):
        raw = (f'Validating {name}() func#0...\nverification time 99 usec\n'
               'stack depth 0\nprocessed 5 insns (limit 32000000)\n')
        assert verifier_failure(raw) == ('no terminating verifier diagnostic', None)
        assert classify(verifier_failure(raw)[0]) == 'no_diagnostic'
        assert verifier_failure('10: (95) exit\n' + raw) == ('no terminating verifier diagnostic', None)
