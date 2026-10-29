"""Private BTF follows IPO's physical arguments; native entries keep C ABI."""
import json
import subprocess

from tests.toolchain import build


def test_pruned_scalar_formal_changes_only_private_debug_abi(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
typedef unsigned long word;
__attribute__((noinline)) static word helper(word a, word b, word c,
        word d, word e, word f, _Bool reverse) {
    return reverse ? a-b-c-d-e-f : a+b+c+d+e+f;
}
__attribute__((noinline)) word entry(word a, word b, word c, word d, word e, word f) {
    return helper(a,b,c,d,e,f,0);
}
''')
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
    # The native symbol cannot receive the private, optimized argument layout.
    description.write_text(json.dumps(dict(members=['entry', 'helper'], entry_points=['helper'])))
    result = subprocess.run([str(tool), str(original), str(description), str(tmp_path/'bad.bc')],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert 'native entry needs physical ABI lowering' in result.stderr
