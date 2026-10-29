"""New init definitions keep their lifetime without freeing escaped helpers."""
from pathlib import Path
import subprocess

import pytest

from tools.aot.elf import ELF
from tools.aot.place_sections import place
from tools.aot.x86 import build_decoder


@pytest.fixture
def decoder(tmp_path):
    root = Path(__file__).resolve().parents[2]
    work = root/'.build/kernel-x86_64'
    if not (work/'tools/objtool/arch/x86/lib/inat-tables.c').is_file():
        pytest.skip('kernel instruction tables are not built')
    tool = tmp_path/'decoder.so'
    build_decoder(root/'kernel', work, tool)
    return tool


@pytest.mark.parametrize('escape', [False, True])
def test_source_init_and_direct_caller_lifetime(tmp_path, decoder, escape):
    def compile(name, body):
        source, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        source.write_text(body)
        subprocess.run(['clang-18', '-O2', '-fPIC', '-ffunction-sections',
                        '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(obj)], check=True)
        return obj
    native = compile('native', 'int boot(void) { return 1; } long resident(void) { return 0; } '
                     '__attribute__((section(".init.text"))) int leaf(void) { return 7; }')
    entries = []
    for name, body, new in [
        ('boot', 'extern int helper(void); int boot(void) { return helper(); }', False),
        ('helper', 'extern int leaf(void); int helper(void) { return leaf(); }', True),
        ('unused_helper', 'extern int leaf(void); int unused_helper(void) { return leaf(); }', True),
        ('new_stub', 'extern int leaf(void); int new_stub(void) { return leaf(); }', True),
    ]:
        obj = compile(name, body)
        entries.append(dict(function=name, object=str(obj), tier='trusted', new=new))
    # Give boot its actual native init section, as in the real captured image.
    image = ELF(native)
    for _, name, section, _, _ in image.functions():
        if name == 'boot':
            image.sections[section].name = '.init.text.boot'
    image.write(native)
    if escape:
        obj = compile('resident', '__attribute__((visibility("hidden"))) extern int helper(void); '
                      'long resident(void) { return (long)helper; }')
        entries.append(dict(function='resident', object=str(obj), tier='trusted'))
    placed, _ = place(entries, native, {'new_stub': '.init.text'}, decoder, tmp_path/'placed')
    for entry in placed:
        before = ELF(next(e['object'] for e in entries if e['function'] == entry['function']))
        after = ELF(entry['object'])
        _, _, old, _, _ = next(f for f in before.functions() if f[1] == entry['function'])
        _, _, new, _, _ = next(f for f in after.functions() if f[1] == entry['function'])
        assert before.sections[old].data == after.sections[new].data
        if entry['function'] in ('new_stub', 'unused_helper') or entry['function'] == 'helper' and not escape:
            assert after.sections[new].name.startswith('.init.text.')
        elif entry['function'] == 'helper':
            assert not after.sections[new].name.startswith('.init.text.')
