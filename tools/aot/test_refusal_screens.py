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


def test_collector_retains_bodies_until_the_real_image_link(tmp_path):
    import csv
    import gzip
    import io
    import pytest
    from tools.aot.export import collect

    # Two valid bodies share native .text. The collector must preserve both;
    # the final editor must avoid replacing that entire section for one body.
    source = tmp_path/'native.c'
    source.write_text('int first(void){return 1;} int second(void){return 2;}')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', '-fno-asynchronous-unwind-tables',
                    source, '-o', native], check=True)
    raw = tmp_path/'raw'
    objects = raw/'run/objects'
    objects.mkdir(parents=True)
    rows = []
    for ordinal, name in enumerate(('first', 'second')):
        assembly = tmp_path/(name+'.S')
        assembly.write_text(f'''
.section .text.{name},"ax",@progbits
.globl {name}
.type {name},@function
{name}:
mov ${ordinal+11},%eax
ret
.size {name},.-{name}
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
        body = tmp_path/(name+'.o')
        subprocess.run(['clang-18', '-c', assembly, '-o', body], check=True)
        (objects/(body.name+'.gz')).write_bytes(gzip.compress(body.read_bytes()))
        rows.append(dict(program='p'+str(ordinal), index=1, function=name,
                         tier=1, error=0, file=body.name, bytes=body.stat().st_size))
    table = io.StringIO()
    writer = csv.DictWriter(table, list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    (objects/'objects.csv.gz').write_bytes(gzip.compress(table.getvalue().encode()))
    entries = collect(raw, tmp_path/'finished', native, None, None)
    assert {entry['function'] for entry in entries} == {'first', 'second'}
    with pytest.raises(ValueError, match='aliased native body'):
        link(native, tmp_path/'invalid.o', tmp_path/'invalid.csv', replacements=entries)
    # Give the same source its normal independent sections. Both retained
    # bodies now link through the same editor and execute with their new values.
    subprocess.run(['clang-18', '-c', '-ffunction-sections',
                    '-fno-asynchronous-unwind-tables', source, '-o', native], check=True)
    link(native, tmp_path/'image.o', tmp_path/'tiers.csv', replacements=entries)
    source.write_text('extern int first(void),second(void); '
                      'int main(void){return first()!=11 || second()!=12;}')
    subprocess.run(['clang-18', '-no-pie', source, tmp_path/'image.o',
                    '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
