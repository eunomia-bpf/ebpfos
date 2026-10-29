"""Whole-image IBT validation handles valid empty ELF relocation sections."""
from pathlib import Path
import subprocess

from tools.aot.elf import ELF

ROOT = Path(__file__).resolve().parents[2]


def test_objtool_ibt_accepts_empty_data_relocations(tmp_path):
    build = tmp_path/'objtool'
    build.mkdir()
    subprocess.run(['make', '-s', '-C', ROOT/'kernel/tools/objtool',
                    'O='+str(build), '-j2'], check=True)
    source = tmp_path/'empty.S'
    source.write_text('''
.text
.globl sample
.type sample,@function
sample:
endbr64
ret
.size sample,.-sample
.section .note.GNU-stack,"",@progbits
''')
    obj = tmp_path/'empty.o'
    subprocess.run(['clang-18', '-c', source, '-o', obj], check=True)
    image = ELF(obj)
    data = image.add_section('.rodata.empty', bytes(8), flags=2, align=8)
    image.add_section('.rela.rodata.empty', b'', kind=4, link=image.symtab,
                      info=data, align=8, entsize=24)
    image.write(obj)
    subprocess.run([build/'objtool', '--ibt', '--orc', '--link', obj], check=True)


def test_objtool_checks_noinstr_function_sections(tmp_path):
    build = tmp_path/'objtool'
    build.mkdir()
    subprocess.run(['make', '-s', '-C', ROOT/'kernel/tools/objtool',
                    'O='+str(build), '-j2'], check=True)
    source = tmp_path/'noinstr.S'
    source.write_text('''
.section .text.ordinary,"ax",@progbits
.globl ordinary
.type ordinary,@function
ordinary:
ret
.size ordinary,.-ordinary
.section .noinstr.text.restricted,"ax",@progbits
.globl restricted
.type restricted,@function
restricted:
push %rbp
mov %rsp,%rbp
call ordinary
leave
ret
.size restricted,.-restricted
.section .note.GNU-stack,"",@progbits
''')
    obj = tmp_path/'noinstr.o'
    subprocess.run(['clang-18', '-c', source, '-o', obj], check=True)
    result = subprocess.run([build/'objtool', '--noinstr', '--link', obj],
                            capture_output=True, text=True, check=True)
    assert 'call to ordinary() leaves .noinstr.text section' in result.stderr
