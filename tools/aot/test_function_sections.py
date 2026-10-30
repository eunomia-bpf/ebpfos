"""Upstream LTO gives each special kernel function its own original section."""
import subprocess
from pathlib import Path
from tests.toolchain import build
from tools.aot.elf import ELF


def test_lto_producer_retains_original_runtime_capture_cells(tmp_path):
    import json
    import os
    root = Path(__file__).resolve().parents[2]
    plugin = build('../aot/function_sections.cpp', plugin=True)
    source = root/'runtime/tests/runtime_constant_fixture.c'
    initial, output = tmp_path/'source.bc', tmp_path/'native.o'
    subprocess.run(['clang-18', '-O2', '-g', '-flto', '-DP_RUNTIME_UNIT',
                    '-I'+str(root/'kernel/arch/x86/include'), '-c', source,
                    '-o', initial], check=True)
    recipe = tmp_path/'link.json'
    optimized = tmp_path/'native-opt.bc'
    recipe.write_text(json.dumps(dict(native_object=str(tmp_path/'copy.o'), capture_native=True,
                                     native_ir=str(optimized), lto_pass=str(plugin))))
    # The real wrapper captures both machine code and the configured source
    # used by that same link. Use a separate destination for its native copy.
    subprocess.run([str(root/'tools/aot/ld.py'), '-r', str(initial), '-o', 'vmlinux.o'],
                   cwd=tmp_path, env={**os.environ, 'AOTLINK_CONFIG':str(recipe)}, check=True)
    output = tmp_path/'vmlinux.o'
    image = ELF(output)
    for name in ('__ebpfos_captured_runtime_ptr_p_runtime_value',
                 '__ebpfos_captured_runtime_shift_p_runtime_shift'):
        symbols = [symbol for symbol in image.symbols if image.symbol_name(symbol) == name]
        assert len(symbols) == 1
        symbol = symbols[0]
        assert image.sections[symbol[3]].name == '.data..ro_after_init'
    # Readers still use their original patch immediates. The original boot
    # patch loops also initialize the cells; no live mutable source alias.
    assert any(s.name == 'runtime_ptr_p_runtime_value' for s in image.sections)
    assert any(s.name == 'runtime_shift_p_runtime_shift' for s in image.sections)
    text = subprocess.check_output(['llvm-dis-18', optimized, '-o', '-'], text=True)
    assert '__ebpfos_captured_runtime_ptr_p_runtime_value' in text
    assert (tmp_path/'copy.o').read_bytes() == output.read_bytes()
    assert not list(tmp_path.glob('vmlinux.o.*.bc'))
    assert not (tmp_path/'vmlinux.o.lto.o').exists()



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
        assert not code.startswith(b'\x0f\x1f\x44\x00\x08')
    main=tmp_path/'main.c'
    main.write_text('\n'.join(f'extern unsigned long f{i}(unsigned long);' for i in range(len(families)))+
        '\nint main(void){for(unsigned long x=0;x<4096;x++){'+
        ''.join(f'if(f{i}(x)!=x+{i})return 1;' for i in range(len(families)))+'}return 0;}\n')
    subprocess.run(['clang-18',main,obj,'-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)


def test_sections_do_not_pad_uninstrumented_weak_and_naked_definitions(tmp_path):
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
            assert not code.startswith(b'\x0f\x1f\x44\x00\x08')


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


def test_section_placement_preserves_original_pre_symbol_call_padding(tmp_path):
    plugin = build('../aot/function_sections.cpp', plugin=True)
    source = tmp_path/'prefix.c'
    source.write_text('long public_entry(long x){return x+1;}')
    obj = tmp_path/'prefix.o'
    subprocess.run(['clang-18', '-O2', '-fpatchable-function-entry=16,16',
                    '-fpass-plugin='+str(plugin), '-c', source, '-o', obj], check=True)
    image = ELF(obj)
    _, _, section, start, _ = next(image.functions())
    assert start == 16
    assert not image.sections[section].data[start:].startswith(b'\x0f\x1f\x44\x00\x08')


def test_native_irq_regions_keep_original_instructions(tmp_path):
    from tools.componentizer.plan.test_asm_irq_koperations import source
    plugin=build('plan/x86_ir_pass.cpp',plugin=True)
    text=source.replace('EFFECT','').replace('RESTORE','102')
    text=text.replace('@region(i64 %data) {','@region(i64 %data) #0 {')
    text+='\nattributes #0 = { "ebpfos.native.section"=".init.text" }\n'
    before,after=tmp_path/'source.ll',tmp_path/'lowered.ll'
    before.write_text(text)
    subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),'-passes=p-x86-lower,verify',
                    '-S',before,'-o',after],check=True)
    result=after.read_text()
    assert 'asm sideeffect "cli"' in result
    assert 'asm sideeffect "sti"' in result
    assert 'bpf_local_irq_save' not in result and 'bpf_local_irq_restore' not in result
    # The flags reader may use its single read operation. The source CLI/STI
    # region must not turn into the synthetic composite save/restore calls.
    for line in result.splitlines():
        if 'call' in line and 'inttoptr' in line:
            assert 'i64 101 to ptr' not in line and 'i64 102 to ptr' not in line
