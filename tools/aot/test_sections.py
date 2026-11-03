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


@pytest.mark.parametrize('family', ['.init.text', '.exit.text', '.ref.text', '.noinstr.text'])
@pytest.mark.parametrize('export_metadata', [False, True])
def test_source_family_survives_existing_native_definition_and_helper_chain(tmp_path, decoder, family, export_metadata):
    from tools.aot.link import link
    def compile(name, body):
        source, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        source.write_text(body)
        subprocess.run(['clang-18', '-O2', '-ffunction-sections',
                        '-fno-asynchronous-unwind-tables', '-c', source, '-o', obj], check=True)
        return obj
    # Model a machine object whose placement differs from its retained source
    # IR. Both an existing definition and new outlined bodies must be repaired.
    native = compile('native', 'int root(void) {return 0;} int leaf(void) {return 17;}')
    definitions = [('root', 'extern int helper(void); int root(void) {return helper();}'),
                   ('helper', 'extern int helper2(void); int helper(void) {return helper2();}'),
                   ('helper2', 'extern int leaf(void); int helper2(void) {return leaf();}')]
    entries = [dict(function=name, object=str(compile(name, body)), tier='trusted',
                    **({'new': True} if name != 'root' else {})) for name, body in definitions]
    # An older export can only have its repacked .text section; the retained
    # original IR still decides the native definition's placement.
    entries[0]['source_section'] = '.text'
    if export_metadata:
        for entry in entries[1:]:
            entry.update(source_section=family, derived_section=True)
    placed, decisions = place(entries, native, {'root': family}, decoder, tmp_path/'placed')
    for entry in placed:
        assert entry['section'] == family+'.'+entry['function']
        obj = ELF(entry['object'])
        _, _, section, _, _ = next(obj.functions())
        assert obj.sections[section].name == entry['section']
        assert any(s.name == '.rela'+entry['section'] for s in obj.sections if s.header[1] == 4)
    # Outlined helpers are appended after an already large native image.
    image = ELF(native)
    while len(image.sections) < 0xff00:
        image.add_section('.empty', b'')
    image.write(native)
    linked = tmp_path/'linked.o'
    link(native, linked, tmp_path/'tiers.csv', replacements=placed)
    image = ELF(linked)
    actual = {name:image.sections[section].name for _,name,section,_,_ in image.functions()}
    for entry in placed:
        assert actual[entry['function']] == entry['section']
    check = tmp_path/'check.c'
    check.write_text('extern int root(void); int main(void) {return root()!=17;}')
    subprocess.run(['clang-18', '-static', check, linked, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_derived_helper_retains_a_shared_custom_section(tmp_path, decoder):
    native = tmp_path/'native.o'
    source = tmp_path/'native.c'
    source.write_text('int root(void){return 0;}')
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    entries = []
    for name, body in [('root', 'extern int helper(void);int root(void){return helper();}'),
                       ('helper', 'int helper(void){return 7;}')]:
        source, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        source.write_text(body)
        subprocess.run(['clang-18', '-c', source, '-o', obj], check=True)
        entries.append(dict(function=name, object=str(obj), tier='trusted',
                            source_section='.custom.text', derived_section=name == 'helper'))
    placed, _ = place(entries, native, {'root': '.custom.text'}, decoder, tmp_path/'placed')
    assert {entry['section'] for entry in placed} == {'.custom.text'}


@pytest.mark.parametrize('family', ['.text', '.exit.text', '.ref.text', '.noinstr.text'])
@pytest.mark.parametrize('export_metadata', [False, True])
def test_shared_boot_and_other_family_helper_stays_permanent(tmp_path, decoder, family, export_metadata):
    def compile(name, body):
        source, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        source.write_text(body)
        subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-c', source, '-o', obj], check=True)
        return obj
    native = compile('native', 'int boot(void){return 1;} int resident(void){return 2;}')
    entries = [dict(function=name, object=str(compile(name, body)), tier='trusted')
               for name, body in [('boot', 'extern int helper(void);int boot(void){return helper();}'),
                                  ('resident', 'extern int helper(void);int resident(void){return helper();}'),
                                  ('helper', 'int helper(void){return 7;}')]]
    if export_metadata:
        # The first load sees only the boot caller; the final image also has
        # the other load's caller. This is inherited placement, not an
        # original LLVM definition's explicit section.
        entries[-1].update(source_section='.init.text', derived_section=True)
    placed, _ = place(entries, native, {'boot': '.init.text', 'resident': family},
                      decoder, tmp_path/'placed')
    assert next(e for e in placed if e['function'] == 'helper')['section'] == '.text.helper'
