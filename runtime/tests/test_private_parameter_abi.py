"""Extraction preserves IPO's physical arguments and the logical source ABI."""
import json
import subprocess
import pytest

from tests.toolchain import build


@pytest.mark.parametrize('formal,expression,actual', [
    ('_Bool reverse', 'reverse ? a-b-c-d-e-f : a+b+c+d+e+f', '0'),
    ('const void *unused', 'a+b+c+d+e+f', '(void *)0'),
])
def test_pruned_formal_changes_only_private_debug_abi(tmp_path, formal, expression, actual):
    source = tmp_path/'source.c'
    source.write_text('''
typedef unsigned long word;
__attribute__((noinline)) static word helper(word a, word b, word c,
        word d, word e, word f, FORMAL) {
    return EXPRESSION;
}
__attribute__((noinline)) word entry(word a, word b, word c, word d, word e, word f) {
    return helper(a,b,c,d,e,f,ACTUAL);
}
'''.replace('FORMAL', formal).replace('EXPRESSION', expression).replace('ACTUAL', actual))
    original, extracted = tmp_path/'source.bc', tmp_path/'component.bc'
    subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', str(source),
                    '-o', str(original)], check=True)
    description = tmp_path/'component.json'
    description.write_text(json.dumps(dict(members=['entry', 'helper'], entry_points=['entry'])))
    tool = build('whole_kernel/trusted_component.cpp')
    subprocess.run([str(tool), str(original), str(description), str(extracted)], check=True)
    subprocess.run(['opt-18', '-passes=verify', str(extracted), '-disable-output'], check=True)
    subprocess.run(['llvm-diff-18', str(original), str(extracted)], check=True)
    text = subprocess.check_output(['llvm-dis-18', str(extracted), '-o', '-'], text=True)
    assert '!ebpfos.source.value-abi' in text
    # Selecting the optimized body as an entry is still an exact cut, not
    # permission to call it through the original C prototype. Native entry
    # binding validates its physical ABI after compilation.
    description.write_text(json.dumps(dict(members=['entry', 'helper'], entry_points=['helper'])))
    entry = tmp_path/'entry.bc'
    result = subprocess.run([str(tool), str(original), str(description), str(entry)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    subprocess.run(['opt-18', '-passes=verify', entry, '-disable-output'], check=True)
    subprocess.run(['llvm-diff-18', original, entry], check=True)


def test_trusted_source_retains_recursive_calls(tmp_path):
    source = tmp_path/'recursive.c'
    source.write_text('''
__attribute__((noinline)) static long helper(long x) {
    return x < 2 ? x : helper(x-1) + helper(x-2);
}
__attribute__((noinline)) long entry(long x) { return helper(x); }
''')
    original, extracted = tmp_path/'source.bc', tmp_path/'component.bc'
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', original], check=True)
    description = tmp_path/'component.json'
    description.write_text(json.dumps(dict(members=['entry', 'helper'], entry_points=['entry'])))
    tool = build('whole_kernel/trusted_component.cpp')
    subprocess.run([tool, original, description, extracted], check=True)
    subprocess.run(['opt-18', '-passes=verify', extracted, '-disable-output'], check=True)
    subprocess.run(['llvm-diff-18', original, extracted], check=True)
    text = subprocess.check_output(['llvm-dis-18', extracted, '-o', '-'], text=True)
    helper = subprocess.check_output(['llvm-extract-18', '--func=helper', '-S', extracted, '-o', '-'], text=True)
    import re
    assert re.search(r'\bcall\b[^\n]*@helper\(', helper)
