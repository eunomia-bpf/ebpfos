"""Reject the configuration mismatch observed in the first A1 image boot."""
import pytest
import subprocess

from tools.aot.elf import ELF
from tools.aot.export import source_layout, patch_sites


def test_source_and_image_member_layout(tmp_path):
    source, image = tmp_path/'source.config', tmp_path/'image.config'
    source.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=131\n')
    image.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=125\n')
    source_layout(source, image)
    image.write_text('# CONFIG_CGROUPS is not set\nCONFIG_PAHOLE_VERSION=125\n')
    with pytest.raises(ValueError, match='CONFIG_CGROUPS'):
        source_layout(source, image)


def test_native_patch_records_need_new_instruction_locations(tmp_path):
    source = tmp_path/'native.S'
    source.write_text('''
.section .text.patched,"ax",@progbits
.globl patched
.type patched,@function
patched: .byte 0xe9
.long 0
ret
.size patched,.-patched
.section __jump_table,"aw",@progbits
.balign 8
.long patched-.
.long patched+5-.
.quad key-.
.section .altinstructions,"a",@progbits
.long patched-.
.long replacement-.
.long 1
.byte 5,1
.section .altinstr_replacement,"ax",@progbits
replacement: nop
''')
    output = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', output], check=True)
    image = ELF(output)
    section = next(i for i, s in enumerate(image.sections) if s.name == '.text.patched')
    assert patch_sites(image)[section] == {'jump_label': 1, 'alternative': 1}
