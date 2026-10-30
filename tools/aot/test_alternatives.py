"""Orphan native side code must not retain edges into displaced bodies."""
from pathlib import Path
import subprocess

import pytest

from tools.aot.elf import ELF, RELA
from tools.aot.link import link


@pytest.fixture
def decoder(tmp_path):
    from tools.aot.x86 import build_decoder
    root = Path(__file__).resolve().parents[2]
    work = root / '.build/kernel-x86_64'
    if not (work/'tools/objtool/arch/x86/lib/inat-tables.c').is_file():
        pytest.skip('kernel instruction tables are not built')
    tool = tmp_path/'decoder.so'
    build_decoder(root/'kernel', work, tool)
    return tool


def fixture(tmp_path, pin=''):
    source, native = tmp_path/'native.S', tmp_path/'native.o'
    source.write_text('''
.section .text.changed,"ax",@progbits
.globl changed
.type changed,@function
changed:
.Lchanged_site: mov $7,%eax
.Lchanged_end: ret
.size changed,.-changed
.section .text.retained,"ax",@progbits
.globl retained
.type retained,@function
retained:
.Lretained_site: mov $9,%eax
.Lretained_end: ret
.size retained,.-retained
.section .altinstr_replacement,"ax",@progbits
.Ldead: jmp .Lchanged_end
.Ldead_end:
.Llive: jmp .Lretained_end
.Llive_end:
.section .altinstructions,"a",@progbits
.long .Lchanged_site - .
.long .Ldead - .
.long 0
.byte 5, .Ldead_end-.Ldead
.long .Lretained_site - .
'''+('.long .Ldead - .\n' if pin == 'shared' else '.long .Llive - .\n')+'''
.long 0
.byte 5, 5
.section .return_sites,"a",@progbits
.long .Ldead - .
.long .Llive - .
'''+('''.section .data,"aw",@progbits
.quad .Ldead
''' if pin == 'direct' else '')+'''
.section .note.GNU-stack,"",@progbits
''')
    subprocess.run(['clang-18', '-c', str(source), '-o', str(native)], check=True)
    source = tmp_path/'replacement.c'
    source.write_text('int changed(void) { return 27; }')
    obj = tmp_path/'replacement.o'
    subprocess.run(['clang-18', '-O2', '-fno-pie', '-fno-pic',
                    '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(obj)], check=True)
    return native, [dict(function='changed', object=str(obj), tier='trusted')]


def test_retired_alternative_and_secondary_patch_records(tmp_path):
    native, entries = fixture(tmp_path)
    output = tmp_path/'image.o'
    counts = link(native, output, tmp_path/'tiers.csv', replacements=entries)
    assert counts['trusted'] == 1 and counts['native'] == 1
    image = ELF(output)
    code = next(s for s in image.sections if s.name == '.altinstr_replacement')
    assert code.data[:5] == b'\x90'*5
    assert code.data[5:] == next(s for s in ELF(native).sections
                                if s.name == '.altinstr_replacement').data[5:]
    for name, size in [('.altinstructions', 14), ('.return_sites', 4)]:
        assert len(next(s for s in image.sections if s.name == name).data) == size
    rel = next(s for s in image.sections if s.header[1] == 4 and
               image.sections[s.header[7]].name == '.altinstr_replacement')
    assert len(rel.data) == RELA.size and RELA.unpack(rel.data)[0] >= 5
    source = tmp_path/'main.c'
    source.write_text('int changed(void), retained(void); '
                      'int main(void) { return changed()!=27 || retained()!=9; }')
    binary = tmp_path/'image'
    subprocess.run(['clang-18', '-no-pie', str(source), str(output), '-o', str(binary)], check=True)
    subprocess.run([binary], check=True)


@pytest.mark.parametrize('pin', ['shared', 'direct'])
def test_live_replacement_is_never_erased(tmp_path, pin):
    native, entries = fixture(tmp_path, pin)
    # Its live jump still needs the displaced interior instruction. The
    # existing linker diagnostic must remain; deleting it corrupts the caller.
    with pytest.raises(ValueError, match='Live native reference'):
        link(native, tmp_path/'image.o', tmp_path/'tiers.csv', replacements=entries)


def test_auxiliary_entries_keep_local_branch_closure(tmp_path, decoder):
    source, native = tmp_path/'native.S', tmp_path/'native.o'
    source.write_text('''
.section .text.changed,"ax",@progbits
.globl changed
.type changed,@function
changed: jmp .Ldead
.Lchanged_end: mov $7,%eax
ret
.size changed,.-changed
.section .text.retained,"ax",@progbits
.globl retained
.type retained,@function
retained: jmp .Llive
.Lretained_end: mov $9,%eax
ret
.size retained,.-retained
.section .altinstr_aux,"ax",@progbits
.Ldead: jmp .Lchanged_end
.Llive: jmp .Ltail
.Ltail: jmp .Lretained_end
.section .discard.annotate_data,"M",@progbits,8
.long .Ldead-., 1
.long .Llive-., 1
.long .Ltail-., 1
.section .note.GNU-stack,"",@progbits
''')
    subprocess.run(['clang-18', '-c', str(source), '-o', str(native)], check=True)
    source = tmp_path/'replacement.c'
    source.write_text('int changed(void) { return 27; }')
    obj = tmp_path/'replacement.o'
    subprocess.run(['clang-18', '-O2', '-fno-pie', '-fno-pic',
                    '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(obj)], check=True)
    output = tmp_path/'image.o'
    link(native, output, tmp_path/'tiers.csv',
         replacements=[dict(function='changed', object=str(obj), tier='trusted')], decoder=decoder)
    image = ELF(output)
    code = next(s for s in image.sections if s.name == '.altinstr_aux')
    assert code.data[:5] == b'\x90'*5
    assert len(next(s for s in image.sections if s.name == '.discard.annotate_data').data) == 16
    source.write_text('int changed(void), retained(void); '
                      'int main(void) { return changed()!=27 || retained()!=9; }')
    binary = tmp_path/'image'
    subprocess.run(['clang-18', '-no-pie', str(source), str(output), '-o', str(binary)], check=True)
    subprocess.run([binary], check=True)


@pytest.mark.parametrize('kind,pin', [
    ('fixup', ''), ('fixup', 'record'), ('fixup', 'data'), ('fixup', 'global'),
    ('anonymous', ''), ('anonymous', 'data'), ('anonymous', 'global'),
    ('fixup', 'undecoded'), ('anonymous', 'undecoded'),
])
def test_side_code_retirement_keeps_live_entries(tmp_path, decoder, kind, pin):
    source, native = tmp_path/'native.S', tmp_path/'native.o'
    text = '''
.section .text.changed,"ax",@progbits
.globl changed
.type changed,@function
changed:
.Lchanged_site: jmp dead_entry
.Lchanged_end: ret
.size changed,.-changed
.section .text.retained,"ax",@progbits
.globl retained
.type retained,@function
retained:
.Lretained_site: jmp live_entry
.Lretained_end: ret
.size retained,.-retained
'''
    if kind == 'fixup':
        text += '''
.section .fixup,"ax",@progbits
dead_entry: mov $7,%eax
jmp .Lchanged_end
live_entry: mov $9,%eax
jmp .Lretained_end
.section __ex_table,"a",@progbits
.long .Lchanged_site-.,dead_entry-.,1
.long .Lretained_site-.,'''+('dead_entry' if pin == 'record' else 'live_entry')+'''-.,1
'''
    else:
        text += '''
.section .side.dead,"ax",@progbits
dead_entry: jmp tail_entry
.section .side.tail,"ax",@progbits
tail_entry: mov $7,%eax
jmp .Lchanged_end
.section .side.live,"ax",@progbits
live_entry: mov $9,%eax
jmp .Lretained_end
'''
    if pin == 'global':
        text += '.globl dead_entry\n'
    if pin == 'data':
        text += '.section .data,"aw",@progbits\n.quad '+('dead_entry' if kind == 'fixup' else 'tail_entry')+'\n'
    text += '.section .note.GNU-stack,"",@progbits\n'
    source.write_text(text)
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    replacement = tmp_path/'replacement.c'
    replacement.write_text('int changed(void) { return 27; }')
    obj, output = tmp_path/'replacement.o', tmp_path/'image.o'
    subprocess.run(['clang-18', '-O2', '-fno-pic', '-fno-pie',
                    '-fno-asynchronous-unwind-tables', '-c', replacement, '-o', obj], check=True)
    arguments = dict(replacements=[dict(function='changed', object=str(obj), tier='trusted')],
                     decoder=None if pin == 'undecoded' else decoder)
    if pin:
        # A retained table, data pointer or public entry keeps the old code;
        # its jump still needs the original interior instruction.
        with pytest.raises(ValueError, match='Live native reference'):
            link(native, output, tmp_path/'tiers.csv', **arguments)
        return
    link(native, output, tmp_path/'tiers.csv', **arguments)
    before, after = ELF(native), ELF(output)
    sections = {section.name: section.data for section in after.sections}
    if kind == 'fixup':
        assert sections['.fixup'][:10] == b'\x90'*10
        assert sections['.fixup'][10:] == next(s.data for s in before.sections if s.name == '.fixup')[10:]
        assert len(sections['__ex_table']) == 12
    else:
        assert set(sections['.side.dead']) == set(sections['.side.tail']) == {0x90}
        assert sections['.side.live'] == next(s.data for s in before.sections if s.name == '.side.live')
    source = tmp_path/'main.c'
    source.write_text('int changed(void),retained(void); int main(void) {return changed()!=27 || retained()!=9;}')
    binary = tmp_path/'image'
    subprocess.run(['clang-18', '-no-pie', source, output, '-o', binary], check=True)
    subprocess.run([binary], check=True)
