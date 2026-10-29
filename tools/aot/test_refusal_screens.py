"""Use real ELF linking to check removal of AOT admission predictions.

These native object fixtures test metadata and symbol binding, not BPF
verification, JIT emission or execution of a kernel function.
"""
import subprocess

from tools.aot.elf import ELF
from tools.aot.jit import finish
from tools.aot.link import link
from tools.aot.manifest import manifest


def test_additional_body_keeps_its_section_and_reaches_the_final_link(tmp_path):
    native_source = tmp_path/'native.c'
    native_source.write_text('int resident(void) { return 7; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    native_source, '-o', native], check=True)
    source = tmp_path/'body.S'
    source.write_text('''
.section .text.additional,"ax",@progbits
.globl additional
.type additional,@function
additional:
lea 11(%rdi),%eax
ret
.size additional,.-additional
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
    raw, body = tmp_path/'raw.o', tmp_path/'body.o'
    subprocess.run(['clang-18', '-c', source, '-o', raw], check=True)
    finish(raw, body, section='.kernel.special.text')
    assert ELF(body).sections[next(ELF(body).functions())[2]].name == '.kernel.special.text'
    records = tmp_path/'objects.csv'
    records.write_text('program,index,tier,error,file,bytes\np,0,1,0,body.o,0\n')
    entries = manifest([records], native_image=native)
    assert entries == [dict(function='additional', object=str(body), tier='trusted', new=True)]
    linked = tmp_path/'combined.o'
    counts = link(native, linked, tmp_path/'tiers.csv', replacements=entries)
    assert counts['trusted'] == 1 and counts['native'] == 1
    caller = tmp_path/'caller.c'
    caller.write_text('extern int additional(int),resident(void); '
                      'int main(void){return additional(4)!=15 || resident()!=7;}')
    binary = tmp_path/'caller'
    subprocess.run(['clang-18', '-no-pie', caller, linked, '-o', binary], check=True)
    subprocess.run([binary], check=True)
