"""An intermediate tracing-model refusal must not hide the actual load error."""
from tools.aot.census_report import load_reason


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
