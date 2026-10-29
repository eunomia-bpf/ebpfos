"""Retired alternative bytes must not retain relocations into removed code."""
from pathlib import Path
import subprocess

import pytest

from tools.aot.elf import ELF, RELA
from tools.aot.link import link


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


def test_auxiliary_entries_keep_local_branch_closure(tmp_path):
    root = Path(__file__).resolve().parents[2]
    work = root/'.build/kernel-x86_64'
    if not (work/'tools/objtool/arch/x86/lib/inat-tables.c').is_file():
        pytest.skip('kernel instruction tables are not built')
    from tools.aot.x86 import build_decoder
    decoder = tmp_path/'decoder.so'
    build_decoder(root/'kernel', work, decoder)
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
