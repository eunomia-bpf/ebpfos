"""Reject the configuration mismatch observed in the first A1 image boot."""
import pytest
import subprocess

from tools.aot.elf import ELF
from tools.aot.export import source_layout


def test_source_and_image_member_layout(tmp_path):
    source, image = tmp_path/'source.config', tmp_path/'image.config'
    source.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=131\n')
    image.write_text('CONFIG_CGROUPS=y\nCONFIG_PAHOLE_VERSION=125\n')
    source_layout(source, image)
    image.write_text('# CONFIG_CGROUPS is not set\nCONFIG_PAHOLE_VERSION=125\n')
    with pytest.raises(ValueError, match='CONFIG_CGROUPS'):
        source_layout(source, image)


def test_census_root_absent_from_native_still_enters_the_image(tmp_path):
    # This is a collector/linker ELF fixture, not a verifier or JIT receipt.
    import csv
    import gzip
    from pathlib import Path
    from tools.aot.export import collect
    from tools.aot.link import link

    root = Path(__file__).resolve().parents[2]
    tool = tmp_path/'objtool'
    tool.mkdir()
    subprocess.run(['make', '-s', '-C', root/'kernel/tools/objtool', 'O='+str(tool), '-j2'], check=True)
    source = tmp_path/'native.c'
    source.write_text('int resident(void) { return 1; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    '-c', source, '-o', native], check=True)
    assembly = tmp_path/'orphan.S'
    assembly.write_text('''
.section .text.orphan,"ax",@progbits
.globl orphan
.type orphan,@function
orphan:
push %rbp
mov %rsp,%rbp
mov $41,%eax
leave
ret
.size orphan,.-orphan
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
    exported = tmp_path/'orphan.o'
    subprocess.run(['clang-18', '-c', assembly, '-o', exported], check=True)
    raw = tmp_path/'raw'
    objects = raw/'run/objects'
    objects.mkdir(parents=True)
    (objects/'orphan.o.gz').write_bytes(gzip.compress(exported.read_bytes()))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(
        ('program,index,function,tier,error,file,bytes\nentry-0,1,orphan,1,0,orphan.o,'+
         str(exported.stat().st_size)+'\n').encode()))
    config = tmp_path/'config'
    config.write_text('')
    entries = collect(raw, tmp_path/'objects', native, tool/'objtool', config)
    assert len(entries) == 1 and entries[0]['function'] == 'orphan' and entries[0]['new']
    output = tmp_path/'image.o'
    result = link(native, output, tmp_path/'tiers.csv', replacements=entries)
    assert result['trusted'] == 1 and result['native'] == 1
    source.write_text('extern int orphan(void),resident(void);int main(void){return orphan()!=41||resident()!=1;}')
    subprocess.run(['clang-18', '-no-pie', source, output, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
