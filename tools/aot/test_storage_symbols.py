"""The AOT producer keeps original local allocation names after full LTO."""
import subprocess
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
    subprocess.run(['ld.lld-18', '-r', '--load-pass-plugin='+str(plugin), *inputs, '-o', output], check=True)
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
