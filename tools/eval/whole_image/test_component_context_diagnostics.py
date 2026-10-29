"""A real W2 context-width rejection keeps its named member and class."""
from tools.eval.whole_image.component_census import failed_member
from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure


def test_context_pointer_width_is_distinct_from_other_btf_errors():
    text = "12: (71) r0 = *(u8 *)(r1 +0)\nfunc 'private' size 1 must be 8\n"
    diagnostic, instruction = verifier_failure(text)
    assert instruction == 12
    assert classify(diagnostic) == 'program_context'
    assert failed_member(diagnostic, ['entry', 'private']) == 'private'
    assert classify('arg#0 expected pointer prototype') == 'btf_prototype'
