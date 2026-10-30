"""Upstream LTO gives each special kernel function its own original section."""
import subprocess
from pathlib import Path
from tests.toolchain import build
from tools.aot.elf import ELF


def test_lto_splits_explicit_kernel_function_section_families(tmp_path):
    plugin=build('../aot/function_sections.cpp',plugin=True)
    families=['.text','.init.text','.ref.text','.noinstr.text','.sched.text',
              '.spinlock.text','.cpuidle.text','.entry.text','.exit.text','.init.text.nofill']
    source=tmp_path/'source.c'
    source.write_text('\n'.join(
        f'__attribute__((noinline,used,section("{section}"))) unsigned long f{i}(unsigned long x){{return x+{i};}}'
        for i,section in enumerate(families)))
    subprocess.run(['clang-18','-O2','-flto','-ffunction-sections','-c',source,'-o',tmp_path/'source.bc'],check=True)
    obj=tmp_path/'source.o'
    subprocess.run(['ld.lld-18','-r','--load-pass-plugin='+str(plugin),tmp_path/'source.bc','-o',obj],check=True)
    image=ELF(obj)
    placements={name:image.sections[section].name for _,name,section,_,_ in image.functions()}
    assert placements=={f'f{i}':section+f'.f{i}' for i,section in enumerate(families)}
    for _, _, section, start, _ in image.functions():
        code = image.sections[section].data[start:]
        assert code.startswith(b'\x0f\x1f\x44\x00\x08')
    main=tmp_path/'main.c'
    main.write_text('\n'.join(f'extern unsigned long f{i}(unsigned long);' for i in range(len(families)))+
        '\nint main(void){for(unsigned long x=0;x<4096;x++){'+
        ''.join(f'if(f{i}(x)!=x+{i})return 1;' for i in range(len(families)))+'}return 0;}\n')
    subprocess.run(['clang-18',main,obj,'-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)


def test_reservations_include_uninstrumented_weak_and_naked_definitions(tmp_path):
    plugin = build('../aot/function_sections.cpp', plugin=True)
    source = tmp_path/'entries.c'
    source.write_text('''
__attribute__((noinline,no_instrument_function)) long plain(long x){return x+3;}
__attribute__((noinline,weak)) long weak_entry(long x){return x+7;}
__attribute__((noinline,used)) static long local_entry(long x){return x+11;}
__attribute__((naked)) void naked_entry(void){__asm__("ret");}
''')
    for landing in (False, True):
        obj = tmp_path/f'entries-{landing}.o'
        subprocess.run(['clang-18', '-O2', '-ffunction-sections',
                        '-fcf-protection='+('branch' if landing else 'none'),
                        '-fpass-plugin='+str(plugin), '-c', source, '-o', obj], check=True)
        image = ELF(obj)
        for _, _, section, start, _ in image.functions():
            code = image.sections[section].data[start:]
            if landing:
                assert code.startswith(b'\xf3\x0f\x1e\xfa')
                code = code[4:]
            assert code.startswith(b'\x0f\x1f\x44\x00\x08')


def test_lto_renamed_local_functions_get_distinct_init_sections(tmp_path):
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
    subprocess.run(['ld.lld-18', '-r', '--load-pass-plugin='+str(plugin),
                    *objects, '-o', linked], check=True)
    image = ELF(linked)
    functions = [(name, section) for _, name, section, _, _ in image.functions()
                 if name.startswith('same')]
    assert len(functions) == 2 and len({section for _, section in functions}) == 2
    assert all(image.sections[section].name == '.init.text.'+name
               for name, section in functions)
    main = tmp_path/'main.c'
    main.write_text('extern unsigned caller0(unsigned),caller1(unsigned);'
                    'int main(void){return caller0(7)!=8||caller1(7)!=9;}')
    subprocess.run(['clang-18', main, linked, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_entry_reservation_preserves_pre_symbol_call_padding(tmp_path):
    plugin = build('../aot/function_sections.cpp', plugin=True)
    source = tmp_path/'prefix.c'
    source.write_text('long public_entry(long x){return x+1;}')
    obj = tmp_path/'prefix.o'
    subprocess.run(['clang-18', '-O2', '-fpatchable-function-entry=16,16',
                    '-fpass-plugin='+str(plugin), '-c', source, '-o', obj], check=True)
    image = ELF(obj)
    _, _, section, start, _ = next(image.functions())
    assert start == 16
    assert image.sections[section].data[start:].startswith(b'\x0f\x1f\x44\x00\x08')
