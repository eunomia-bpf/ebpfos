"""LTO spelling changes preserve the original C function declaration."""
import json
import os
import re
import subprocess

import pytest
from tests.toolchain import build


@pytest.mark.parametrize('case', ['call', 'address', 'existing', 'checksum', 'line', 'no-debug', 'elf-linkage'])
def test_static_function_binding(tmp_path, case):
    def run(*argv, **kwargs):
        return subprocess.check_output(list(map(str, argv)), **kwargs)

    source = tmp_path/'source.c'
    source.write_text('''
static long native(long x) __asm__("native.image.37");
static __attribute__((noinline,used)) long native(long x) { return x*3+1; }
long entry(long x) { return native(x)+7; }
void address(long (**p)(long)) { *p=native; }
int main(void) { return entry(3)!=17; }
''')
    image = tmp_path/'native'
    run('clang-18', '-g', '-gdwarf-5', '-O2', '-no-pie', source, '-o', image)
    run('pahole', '-J', image)
    if case == 'elf-linkage':
        run('llvm-objcopy-18', '--redefine-sym=native.image.37=native.address.51', image)
    if case == 'no-debug':
        run('llvm-strip-18', '--strip-debug', image)
    text = run('clang-18', '-g', '-gdwarf-5', '-O2', '-S', '-emit-llvm', source, '-o', '-', text=True)
    old = 'native.image.37' if case == 'existing' else 'native.source.9'
    text = text.replace('@native.image.37', '@'+old)
    if case == 'checksum':
        text = re.sub(r'checksum: "[0-9a-f]{32}"', 'checksum: "'+'0'*32+'"', text)
    if case == 'line':
        text = re.sub(r'(!DISubprogram\(name: "native",[^\n]*?line: )\d+', r'\g<1>99', text)
    (tmp_path/'source.ll').write_text(text)
    root = 'address' if case == 'address' else 'entry'
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=[root], entry_points=[root])))
    selected = tmp_path/'selected.bc'
    run(build('whole_kernel/trusted_component.cpp'), tmp_path/'source.ll', component, selected)
    selected_ir = run('llvm-dis-18', selected, '-o', '-', text=True)
    assert 'DISubprogram(name: "native",' in selected_ir
    bound = tmp_path/'bound.bc'
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    env = {**os.environ, 'EBPFOS_NATIVE_IMAGE': str(image)}
    run('opt-18', '-load-pass-plugin='+str(plugin), '-passes=ebpfos-native-kernel-globals,verify',
        selected, '-o', bound, env=env)
    after = run('llvm-dis-18', bound, '-o', '-', text=True)
    expected = ('native.address.51' if case == 'elf-linkage' else
                'native.image.37' if case in ['call', 'address', 'existing'] else old)
    assert '@'+expected+'(' in after
    # Rebinding changes the symbol operand, never the source instructions.
    projected = tmp_path/'projected.ll'
    projected.write_text(after.replace('@'+expected, '@'+old))
    run('llvm-diff-18', selected, projected, root)
    repeated = tmp_path/'repeat.bc'
    run('opt-18', '-load-pass-plugin='+str(plugin), '-passes=ebpfos-native-kernel-globals,verify',
        bound, '-o', repeated, env=env)
    run('llvm-diff-18', bound, repeated)


def test_header_static_instances_do_not_bind_to_each_other(tmp_path):
    def run(*argv, **kwargs):
        return subprocess.check_output(list(map(str, argv)), **kwargs)

    (tmp_path/'header.h').write_text('''
static long native(long x) __asm__(SYMBOL);
static __attribute__((noinline,used)) long native(long x) { return x*3+INCREMENT; }
long ENTRY(long x) { return native(x); }
''')
    for name, increment in [('one', 1), ('two', 2)]:
        (tmp_path/(name+'.c')).write_text('#define SYMBOL "native.'+name+'"\n'+
            '#define INCREMENT '+str(increment)+'\n#define ENTRY '+name+'\n#include "header.h"\n')
    main = tmp_path/'main.c'
    main.write_text('long one(long),two(long); int main(void){return one(1)!=4 || two(1)!=5;}')
    image = tmp_path/'native'
    run('clang-18', '-g', '-gdwarf-5', '-O2', '-no-pie', tmp_path/'one.c', tmp_path/'two.c', main, '-o', image)
    run(image)
    text = run('clang-18', '-g', '-gdwarf-5', '-O2', '-S', '-emit-llvm', tmp_path/'one.c', '-o', '-', text=True)
    (tmp_path/'source.ll').write_text(text.replace('@native.one', '@native.source.9'))
    component = tmp_path/'component.json'
    component.write_text(json.dumps(dict(members=['one'], entry_points=['one'])))
    selected = tmp_path/'selected.bc'
    run(build('whole_kernel/trusted_component.cpp'), tmp_path/'source.ll', component, selected)
    bound = tmp_path/'bound.bc'
    assert run(build('native_set/test_source_static_functions.cpp'), selected, image, bound).strip() == b'0'
    run('llvm-diff-18', selected, bound)
