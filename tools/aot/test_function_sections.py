"""Upstream LTO gives each special kernel function its own original section."""
import subprocess
from pathlib import Path
from tests.toolchain import build
from tools.aot.elf import ELF








def test_lto_renamed_local_functions_get_distinct_init_sections(tmp_path, monkeypatch):
    monkeypatch.setenv('EBPFOS_NATIVE_SOURCE_TREE', str(tmp_path))
    monkeypatch.setenv('EBPFOS_NATIVE_BUILD_TREE', str(tmp_path))
    plugin = build('../aot/function_sections.cpp', plugin=True)
    objects = []
    for i in range(2):
        source, obj = tmp_path/f'unit-{i}.c', tmp_path/f'unit-{i}.bc'
        source.write_text('__attribute__((noinline,used,section(".init.text"))) '
            f'static unsigned same(unsigned x){{return x+{i+1};}}'
            f'unsigned caller{i}(unsigned x){{return same(x);}}')
        subprocess.run(['clang-18', '-O2', '-g', '-flto', '-ffunction-sections',
                        '-fpass-plugin='+str(plugin), '-c', source, '-o', obj], check=True)
        objects.append(obj)
    linked = tmp_path/'linked.o'
    subprocess.run(['ld.lld-18', '-r', '--save-temps', '--load-pass-plugin='+str(plugin),
                    *objects, '-o', linked], check=True)
    image = ELF(linked)
    functions = [(name, section) for _, name, section, _, _ in image.functions()
                 if name.startswith('same')]
    assert len(functions) == 2 and len({section for _, section in functions}) == 2
    assert all(image.sections[section].name == '.init.text.'+name
               for name, section in functions)
    debug = subprocess.check_output(['llvm-dwarfdump-18', '--name=same', linked], text=True)
    for name, _ in functions:
        assert 'DW_AT_linkage_name\t("'+name+'")' in debug
    main = tmp_path/'main.c'
    main.write_text('extern unsigned caller0(unsigned),caller1(unsigned);'
                    'int main(void){return caller0(7)!=8||caller1(7)!=9;}')
    subprocess.run(['clang-18', main, linked, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
