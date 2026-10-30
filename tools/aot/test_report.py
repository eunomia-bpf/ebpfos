"""An intermediate tracing-model refusal must not hide the actual load error."""
from tools.aot.census_report import load_reason


def test_final_libbpf_refusal_does_not_inherit_previous_object_failure():
    text = '''load diagnostic\tprevious.o\t-22
callee is not registered as a KOperation
trusted AOT preflight retry\tcurrent.o\t-2
libbpf: failed to find BTF for extern 'ordinary_native': -2
load current.o: -2
'''
    assert load_reason(text, '-2') == 'load: missing source import BTF'
    assert load_reason("extern (var ksym) 'init_stack': not found in kernel BTF\n", '-3') == \
        'load: missing native import BTF'
    assert load_reason('trusted AOT preflight retry\tcurrent.o\t-22\n'
                       'unreachable insn 55\nload current.o: -22\n', '-22') == \
        'load: unreachable instructions'


def test_native_and_trusted_fallbacks_keep_their_final_cause():
    text = '''verified rejection\tcaller\t-95
The function _printk with variable args is unsupported.
load diagnostic\tobject-1997.o\t-16
The function _printk with variable args is unsupported.
map is exclusively owned by another BPF program
verification time 311 usec
'''
    assert load_reason(text, '-16') == 'load: program-map ownership conflict'
    assert load_reason(text.replace('map is exclusively owned by another BPF program',
        'kfunc btf_id 32828 is not registered as a KOperation'), '-2') == 'load: stale KOperation BTF binding'
    assert load_reason(text.replace('map is exclusively owned by another BPF program',
        'unrecognised final backend error'), '-3') == 'load: other refusal errno -3'
