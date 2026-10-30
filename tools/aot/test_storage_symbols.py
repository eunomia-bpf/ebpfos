"""The AOT producer keeps original local allocation names after full LTO."""
import subprocess
import os
from tests.toolchain import build
from tools.aot.elf import ELF


def test_lto_storage_names_and_placement(tmp_path):
    plugin = build('../aot/function_sections.cpp', plugin=True)
    inputs = []
    for unit in ['one', 'two']:
        source, obj = tmp_path/(unit+'.c'), tmp_path/(unit+'.bc')
        source.write_text('''
static volatile unsigned long file_value = 17;
static volatile unsigned long section_value __attribute__((section(".data..storage"))) = 23;
volatile unsigned long cpu_'''+unit+''' __attribute__((section(".data..percpu"))) = 31;
unsigned long read_'''+unit+'''(void) {
 static volatile unsigned long cache = 37;
 return file_value ^ section_value ^ cache ^ cpu_'''+unit+''';
}
unsigned char literal_'''+unit+'''(unsigned x){return ((volatile unsigned char *)"native storage")[x%14];}
''')
        subprocess.run(['clang-18', '-O2', '-g', '-gdwarf-5', '-flto', '-c', source, '-o', obj], check=True)
        inputs.append(obj)
    output = tmp_path/'native.o'
    subprocess.run(['ld.lld-18', '-r', '--save-temps', '--load-pass-plugin='+str(plugin), *inputs, '-o', output], check=True)
    image = ELF(output)
    debug = subprocess.check_output(['llvm-dwarfdump-18', '--debug-info', output], text=True)
    for symbol, section in zip(image.symbols, image.symbol_sections):
        name = image.symbol_name(symbol)
        if name.startswith(('file_value', 'section_value', 'read_one.cache', 'read_two.cache')):
            assert symbol[1] >> 4 == 0 and symbol[1] & 15 == 1
            assert 'DW_AT_linkage_name\t("'+name+'")' in debug
            if name.startswith('section_value'):
                assert image.sections[section].name == '.data..storage'
        if name.startswith('cpu_'):
            assert image.sections[section].name == '.data..percpu'
    # Both declarations survive separately, with their own original bytes.
    locals = [image.symbol_name(s) for s in image.symbols if image.symbol_name(s).startswith('file_value')]
    assert len(locals) == 2 and len(set(locals)) == 2
    assert any(image.symbol_name(s).startswith('.str') and s[1] >> 4 == 0
               and section != 0 for s,section in zip(image.symbols,image.symbol_sections))
    # Bind the very module that emitted the native object. Anonymous pools
    # must retain that object's spelling, rather than a private BPF copy.
    optimized, = tmp_path.glob('native.o.*.opt.bc')
    bound = tmp_path/'bound.bc'
    storage = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(storage),
        '-passes=ebpfos-native-kernel-globals,verify', optimized, '-o', bound], check=True,
        env={**os.environ,'EBPFOS_NATIVE_IMAGE':str(output)})
    obj = tmp_path/'program.o'
    subprocess.run(['llc-18', '-march=bpf', '-filetype=obj', bound, '-o', obj], check=True)
    program = ELF(obj, machine=247)
    native_names = {image.symbol_name(s) for s in image.symbols}
    pools = {program.symbol_name(s) for s in program.symbols if program.symbol_name(s).startswith('.str')}
    assert pools and pools <= native_names
    assert all(s[3] == 0 for s in program.symbols if program.symbol_name(s) in pools)
