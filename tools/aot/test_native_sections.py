"""A real ELF link keeps unknown assembly storage within native boot ranges."""
from pathlib import Path
import subprocess

import pytest

from tools.aot.elf import ELF
from tools.aot.native_sections import complete_script, link_arguments


SCRIPT = '''SECTIONS {
 . = 0x100000;
 .text : { _text = .; *(.text .text.*) }
 _etext = .;
 .rodata : { *(.rodata .rodata.*) }
 .data : { *(.data .data.*) _edata = .; }
 .records : { KEEP(*(SORT_BY_NAME(kept_*))) }
 .bss : { __bss_start = .; *(.bss .bss.*) . = ALIGN(4096); __bss_stop = .; }
 __end_of_kernel_reserve = .;
 .brk : { . += 4096; }
 _end = .;
}
'''


@pytest.mark.parametrize('option,stem', [
    ('-T', 'unfamiliar'), ('-T', 'SORT_BY_NAME'),
    ('--script', 'unfamiliar'), ('--script', 'another_name'),
    ('--script', 'SORT_BY_NAME'), ('--script=', 'unfamiliar'),
    ('--script=', 'another_name'), ('--script=', 'SORT_BY_NAME'),
])
def test_unknown_allocated_inputs_are_reserved_and_cleared(tmp_path, stem, option):
    source, obj = tmp_path/'input.s', tmp_path/'input.o'
    source.write_text(f'''.text
.globl entry
entry: ret
.pushsection .{stem}.code,"ax"
.globl extra_text
extra_text: ret
.popsection
.pushsection .{stem}.readonly,"a"
.globl extra_readonly
extra_readonly: .quad 17
.popsection
.pushsection {stem},"aw"
.globl extra_data
extra_data: .quad __start_{stem},__stop_{stem}
.popsection
.pushsection .{stem}.zero,"aw",@nobits
.balign 64
.globl extra_zero
extra_zero: .zero 24
.popsection
.pushsection kept_record,"a"
.quad entry
.popsection
''')
    subprocess.run(['clang-18', '-c', source, '-o', obj], check=True)
    metadata = tmp_path/'metadata.c'
    metadata.write_text('const char generated_metadata[]="native metadata";')
    bitcode = tmp_path/'metadata.o'
    subprocess.run(['clang-18', '-flto', '-c', metadata, '-o', bitcode], check=True)
    stripped_source, stripped = tmp_path/'stripped.s', tmp_path/'stripped.o'
    stripped_source.write_text('.section .rodata.generated,"a"\n.byte 51\n')
    subprocess.run(['clang-18', '-c', stripped_source, '-o', stripped], check=True)
    subprocess.run(['llvm-objcopy-18', '--strip-all', stripped], check=True)
    script = tmp_path/'native.lds'
    script.write_text(SCRIPT)
    output = tmp_path/'image'
    selector = [option + str(script)] if option.endswith('=') else [option, str(script)]
    arguments = [*selector, '-o', str(output), str(obj), str(bitcode), str(stripped)]
    rewritten = link_arguments(arguments, tmp_path)
    assert rewritten != arguments
    subprocess.run(['ld.lld-18', *rewritten], check=True)
    image = ELF(output, relocatable=False)
    symbols = {image.symbol_name(s): s for s in image.symbols}
    values = {name: s[4] for name, s in symbols.items()}
    assert values['_text'] <= values['extra_text'] < values['_etext']
    assert values['__bss_start'] <= values['extra_zero']
    assert values['extra_zero'] + 24 <= values['__bss_stop'] <= values['__end_of_kernel_reserve']
    assert values['extra_zero'] % 64 == 0
    assert values['__start_' + stem] == values['extra_data']
    assert values['__stop_' + stem] - values['extra_data'] == 16
    assert image.sections[symbols['extra_zero'][3]].header[1] == 8
    assert image.sections[symbols['extra_data'][3]].name == '.data'
    assert image.sections[symbols['extra_readonly'][3]].name == '.rodata'
    assert any(s.name == '.records' and len(s.data) == 8 for s in image.sections)
    # Every input is now matched, including nested SORT selectors.
    path = rewritten[0].split('=', 1)[1] if option.endswith('=') else rewritten[1]
    completed = Path(path).read_text()
    assert complete_script(completed, ELF(obj).sections) == completed
    assert script.read_text() == SCRIPT


def test_relocatable_and_decompressor_links_keep_their_script(tmp_path):
    script = tmp_path/'compressed.lds'
    script.write_text('SECTIONS { .text : { *(.text*) } }')
    for arguments in [['-T', str(script)], ['-r', '-T', str(script)], ['-Ttext=0']]:
        assert link_arguments(arguments, tmp_path) == arguments
    source=tmp_path/'data.s';obj=tmp_path/'data.o'
    source.write_text('.section custom_data,"aw"\n.globl value\nvalue: .quad 19\n')
    subprocess.run(['clang-18','-c',source,'-o',obj],check=True)
    for label,template in [('orphan','SECTIONS { .text : { *(.text*) } }'),
                           ('external-boundary','SECTIONS { .text : { *(.text*) } .data : { *(.data*) } _edata = .; }')]:
        completed=complete_script(template,ELF(obj).sections)
        actual=tmp_path/(label+'.lds');actual.write_text(completed)
        output=tmp_path/(label+'.elf')
        subprocess.run(['ld.lld-18','-T',actual,obj,'-o',output],check=True)
        image=ELF(output,relocatable=False)
        value=next(symbol for symbol in image.symbols if image.symbol_name(symbol)=='value')
        section=image.sections[value[3]]
        assert section.data[value[4]-section.header[3]:value[4]-section.header[3]+8]==(19).to_bytes(8,'little')
        if label=='external-boundary':
            assert section.name=='.data'
            end=next(symbol[4] for symbol in image.symbols if image.symbol_name(symbol)=='_edata')
            assert value[4]+8<=end
