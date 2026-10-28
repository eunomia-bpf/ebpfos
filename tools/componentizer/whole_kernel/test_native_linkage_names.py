"""Native linkage metadata changes without changing source identity or code."""
import re
import subprocess

from tests.toolchain import build


def test_native_linkage_names(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long source(long x){return x*3;}')
    ir = tmp_path/'source.ll'
    subprocess.run(['clang-18', '-g', '-O2', '-S', '-emit-llvm', source, '-o', ir], check=True)
    # Model the symbol rename performed by LTO, retaining the source DIE.
    ir.write_text(ir.read_text().replace('@source(', '@source.123('))
    output = tmp_path/'after.bc'
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin), '-passes=wk-native-linkage-names,verify',
                    ir, '-o', output], check=True)
    subprocess.run(['llvm-diff-18', ir, output], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    assert re.search(r'DISubprogram\(name: "source", linkageName: "source\.123"', text)
