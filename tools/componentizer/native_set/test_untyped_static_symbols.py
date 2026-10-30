"""An address-only binding does not require a typed allocation-size proof."""
import json
import os
import re
import subprocess

import pytest
from tests.toolchain import build


@pytest.mark.parametrize('scope', ['file', 'function'])
@pytest.mark.parametrize('producer', ['plain', 'native'])
@pytest.mark.parametrize('dwarf', [4, 5])
@pytest.mark.parametrize('source_path', ['same', 'different'])
@pytest.mark.parametrize('artifact', ['linked', 'object'])
def test_untyped_static_symbol_uses_native_address(tmp_path, scope, producer, dwarf, source_path, artifact):
    def run(*args, **kwargs):
        return subprocess.check_output(list(map(str, args)), **kwargs)
    declaration = 'static volatile unsigned long value __asm__("original.llvm.91") = 17;'
    source = tmp_path/'source.c'
    source.write_text((declaration if scope == 'file' else '') +
        'unsigned long read_value(void){'+(declaration if scope == 'function' else '')+
        'return value;} int main(void){return read_value()!=17;}')
    image = tmp_path/'image'
    flags = ['-fpass-plugin='+str(build('../aot/function_sections.cpp', plugin=True))] if producer == 'native' else []
    run('clang-18', '-O1', '-g', '-gdwarf-'+str(dwarf),
        '-c' if artifact == 'object' else '-no-pie', *flags, source, '-o', image)
    text = run('clang-18', '-target', 'bpf', '-O0', '-g', '-gdwarf-5', '-emit-llvm', '-S', source, '-o', '-', text=True)
    text = text.replace('@original.llvm.91', '@source.llvm.37')
    if source_path == 'different':
        text = text.replace(str(source), str(tmp_path/'other'/'source.c'))
    # A representation mismatch cannot grant typed bounds, but neither can
    # it prevent an ordinary relocation from naming the original allocation.
    text, changed = re.subn(r'(@source.llvm.37 = internal global )i64 17', r'\1i32 17', text)
    assert changed == 1
    initial = tmp_path/'source.ll'
    initial.write_text(text)
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    output = tmp_path/'bound.bc'
    rows = json.loads(run('opt-18', '-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify', initial, '-o', output,
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(image)}))['bindings']
    recovered = dwarf == 5 or source_path == 'same'
    symbol = 'original.llvm.91' if recovered else 'source.llvm.37'
    assert any(row.get('symbol') == symbol and
        row['status'] == 'native symbol relocation' for row in rows)
    if recovered:
        assert any(row.get('source_symbol') == 'source.llvm.37' for row in rows)
    bound = run('llvm-dis-18', output, '-o', '-', text=True)
    assert '@'+symbol+' = external global i32, section ".ksyms"' in bound
    projected = tmp_path/'projected.ll'
    projected.write_text(bound.replace('@original.llvm.91', '@source.llvm.37'))
    run('llvm-diff-18', initial, projected, 'read_value')
    run('llc-18', '-march=bpf', '-filetype=obj', output, '-o', tmp_path/'program.o')
    relocs = run('llvm-readelf-18', '-r', tmp_path/'program.o', text=True)
    assert symbol in relocs


@pytest.mark.parametrize('type_graph', ['absent', 'present'])
@pytest.mark.parametrize('artifact', ['linked', 'object'])
def test_static_names_follow_declarations_through_a_rename_cycle(tmp_path, type_graph, artifact):
    def run(*args, **kwargs):
        return subprocess.check_output(list(map(str, args)), **kwargs)
    source = tmp_path/'source.c'
    source.write_text('''
static volatile unsigned long first __asm__("original.llvm.91") = 17;
static volatile unsigned long second __asm__("original.llvm.92") __attribute__((section(".data.other"))) = 29;
unsigned long read_first(void){return first;}
unsigned long read_second(void){return second;}
int main(void){return read_first()!=17 || read_second()!=29;}
''')
    image = tmp_path/'image'
    run('clang-18', '-O0', '-g', '-gdwarf-5',
        '-c' if artifact == 'object' else '-no-pie', source, '-o', image)
    if type_graph == 'present':
        run('clang-18', '-target', 'bpf', '-O0', '-g', '-c', source, '-o', tmp_path/'types.o')
        run('llvm-objcopy-18', '--dump-section=.BTF='+str(tmp_path/'types.btf'), tmp_path/'types.o')
        run('llvm-objcopy-18', '--add-section=.BTF='+str(tmp_path/'types.btf'), image, tmp_path/'typed-image')
        image = tmp_path/'typed-image'
    original = run('clang-18', '-O0', '-g', '-gdwarf-5', '-emit-llvm', '-S', source,
                   '-o', '-', text=True)
    native_ir = tmp_path/'native.ll'
    native_ir.write_text(original)
    # The compiler's local labels have exchanged suffixes. Source debug
    # declarations still identify their distinct original allocations.
    swapped = original.replace('@original.llvm.91', '@temporary.name')
    swapped = swapped.replace('@original.llvm.92', '@original.llvm.91')
    swapped = swapped.replace('@temporary.name', '@original.llvm.92')
    initial = tmp_path/'source.ll'
    initial.write_text(swapped)
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    output = tmp_path/'bound.bc'
    bindings = json.loads(run('opt-18', '-load-pass-plugin='+str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify', initial, '-o', output,
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(image)}))['bindings']
    if type_graph == 'present' and artifact == 'linked':
        assert {row['symbol'] for row in bindings if row['status'] == 'typed kernel symbol'} == {
            'original.llvm.91', 'original.llvm.92'}
    run('llvm-diff-18', native_ir, output, 'read_first', 'read_second')
    run('llc-18', '-march=bpf', '-filetype=obj', output, '-o', tmp_path/'program.o')
    relocs = run('llvm-readelf-18', '-r', tmp_path/'program.o', text=True)
    assert 'original.llvm.91' in relocs and 'original.llvm.92' in relocs


@pytest.mark.parametrize('dwarf', [4, 5])
def test_header_statics_follow_their_translation_unit(tmp_path, dwarf):
    def run(*args, **kwargs):
        return subprocess.check_output(list(map(str, args)), **kwargs)
    (tmp_path/'shared.h').write_text('static volatile unsigned long shared = INITIAL;\n')
    objects = []
    for name, value in [('first', 17), ('second', 29)]:
        source = tmp_path/(name+'.c')
        source.write_text('#define INITIAL '+str(value)+'\n#include "shared.h"\n'
            'unsigned long read_'+name+'(void){return shared;}\n')
        obj = tmp_path/(name+'.o')
        run('clang-18', '-O1', '-g', '-gdwarf-'+str(dwarf), '-flto', '-c', source, '-o', obj)
        objects.append(obj)
    producer = build('../aot/function_sections.cpp', plugin=True)
    image = tmp_path/'native.o'
    run('ld.lld-18', '-r', '--save-temps', '--load-pass-plugin='+str(producer), *objects, '-o', image)
    original, = tmp_path.glob('native.o.*.opt.bc')
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    for name in ['first', 'second']:
        text = run('clang-18', '-O1', '-g', '-target', 'bpf', '-S', '-emit-llvm',
                   tmp_path/(name+'.c'), '-o', '-', text=True)
        text = re.sub(r'@shared(?=[^a-zA-Z0-9_.$]|$)', '@compiler.static.314', text)
        source = tmp_path/(name+'.ll')
        source.write_text(text)
        output = tmp_path/(name+'.bc')
        run('opt-18', '-load-pass-plugin='+str(plugin), '-passes=ebpfos-native-kernel-globals,verify',
            source, '-o', output, env={**os.environ, 'EBPFOS_NATIVE_IMAGE':str(image)})
        run('llvm-diff-18', original, output, 'read_'+name)
