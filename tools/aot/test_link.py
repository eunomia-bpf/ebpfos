"""The identity link must retain local calls, data references and init tables."""
from tools import toolchain
import shutil
from pathlib import Path
import csv
import subprocess
import struct
import pytest

from tools.aot.elf import ELF
from tools.aot.link import identity, link
from tools.aot.manifest import manifest



@pytest.mark.parametrize('reader', ['displaced', 'all-displaced', 'native-code',
                                   'native-data', 'named-object', 'retained-section', 'gap'])
def test_displaced_code_retires_only_its_private_jump_tables(tmp_path, reader):
    source = tmp_path/'native.S'
    table_flags = 'aR' if reader == 'retained-section' else 'a'
    named = '.globl table\n.type table,@object\ntable:\n' if reader == 'named-object' else ''
    gap = '.long 0\n' if reader == 'gap' else ''
    source.write_text('''
.section .text.subject,"ax",@progbits
.globl subject
.type subject,@function
subject:
cmp $1,%edi
ja .Lfallback
movslq %edi,%rax
jmp *.Ltable(,%rax,8)
.Lfirst: mov $7,%eax
ret
.Lsecond: mov $11,%eax
ret
.Lfallback: mov $-1,%eax
ret
.size subject,.-subject
''' + f'.section .rodata.table,"{table_flags}",@progbits\n' + named +
        '.Ltable:\n.quad .Lfirst\n' + gap + '.quad .Lsecond\n')
    if reader == 'named-object':
        with source.open('a') as stream:
            stream.write('.size table,.-table\n')
    if reader in ('native-code', 'all-displaced'):
        with source.open('a') as stream:
            stream.write('''
.section .text.reader,"ax",@progbits
.globl reader
.type reader,@function
reader: movabs $.Ltable,%rax
ret
.size reader,.-reader
''')
    if reader == 'native-data':
        with source.open('a') as stream:
            stream.write('''
.section .data.holder,"aw",@progbits
.globl holder
.type holder,@object
holder: .quad .Ltable
.size holder,.-holder
''')
    with source.open('a') as stream:
        stream.write('.section .note.GNU-stack,"",@progbits\n')
    native = tmp_path/'native.o'
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(native)), text=True)
    entries = []
    for name in ['subject', *(['reader'] if reader == 'all-displaced' else [])]:
        source.write_text(f'''
.text
.globl {name}
.type {name},@function
{name}: mov $99,%eax
ret
.size {name},.-{name}
.section .note.GNU-stack,"",@progbits
''')
        obj = tmp_path/(name+'.o')
        subprocess.check_output(('clang-18', '-c', str(source), '-o', str(obj)), text=True)
        entries.append(dict(function=name, object=str(obj), tier='trusted'))
    output = tmp_path/'image.o'
    link(native, output, tmp_path/'tiers.csv', replacements=entries)
    image = ELF(output)
    table = next(s for s in image.sections if s.name == '.rodata.table').data
    records = next(s for s in image.sections if s.name == '.rela.rodata.table').data
    if reader in ('displaced', 'all-displaced'):
        assert table == records == b''
    else:
        assert len(table) == 16+(4 if reader == 'gap' else 0)
        assert len(records) == 48
    # Retained address tables are linked observations; the replacement no
    # longer reads them. This does not execute an arbitrary old interior target.
    main = tmp_path/'main.c'
    main.write_text('extern int subject(int);\n'
                    'int main(void) {return subject(0) == 99 && subject(1) == 99 ? 0 : 1;}\n')
    subprocess.check_output(('clang-18', '-no-pie', str(main), str(output), '-o', str(tmp_path / 'run')), text=True)
    subprocess.run([tmp_path/'run'], check=True)


def test_aot_entries_retain_existing_jit_sites_without_padding(tmp_path):
    from tools.aot.compare_bodies import replacement_entries
    # Canonical AOT names need the replacement manifest; legacy renamed
    # copies remain comparable too. Ordinary native functions stay outside it.
    names = {'first', 'second', 'untouched', 'first__batch_0_entry_1'}
    compared = replacement_entries(names, [{'function': 'first'}, {'function': 'second'},
                                          {'function': 'absent'}])
    assert {key: set(value) for key, value in compared.items()} == {
        'first': {'first', 'first__batch_0_entry_1'}, 'second': {'second'}}
    for retained in (False, True):
        work = tmp_path/str(retained)
        work.mkdir()
        source = work/'native.S'
        source.write_text("""
.section .text.first,"ax",@progbits
.globl first
.type first,@function
first: ret
.size first,.-first
.globl first_alias
.type first_alias,@function
.set first_alias,first
.size first_alias,.-first
.section .text.second,"ax",@progbits
.globl second
.type second,@function
second: ret
.size second,.-second
.section .text.third,"ax",@progbits
.globl third
.type third,@function
 .byte 0x90
.Lthird:
third: ret
.size third,.-third
.section .text.fourth,"ax",@progbits
.globl fourth
.type fourth,@function
fourth: .byte 0x0f,0x1f,0x44,0,8
ret
.size fourth,.-fourth
""")
        with source.open('a') as stream:
            if retained:
                stream.write("""
.section .rodata,"a",@progbits
.Lfunctions: .quad first_alias,.Lthird,fourth
.Loffsets: .byte 4,0,0
.globl ebpfos_native_entry_functions
.type ebpfos_native_entry_functions,@object
ebpfos_native_entry_functions: .quad .Lfunctions
.size ebpfos_native_entry_functions,8
.globl ebpfos_native_entry_offsets
.type ebpfos_native_entry_offsets,@object
ebpfos_native_entry_offsets: .quad .Loffsets
.size ebpfos_native_entry_offsets,8
.globl ebpfos_native_entry_function_count
.type ebpfos_native_entry_function_count,@object
ebpfos_native_entry_function_count: .long 3
.size ebpfos_native_entry_function_count,4
""")
            else:
                # Frozen kernels can carry unresolved weak table references.
                stream.write("""
.weak ebpfos_native_entry_functions
.weak ebpfos_native_entry_offsets
.weak ebpfos_native_entry_function_count
.section .rodata,"a",@progbits
.quad ebpfos_native_entry_functions,ebpfos_native_entry_offsets,ebpfos_native_entry_function_count
""")
            stream.write('.section .note.GNU-stack,"",@progbits\n')
        native = work/'native.o'
        subprocess.check_output(('clang-18', '-c', str(source), '-o', str(native)), text=True)
        entries, originals = [], {'fourth': b'\x0f\x1f\x44\0\x08\xc3'}
        # Replaced reservations are superseded, including a body whose new
        # JIT has no site. Unchanged native reservations must survive.
        for name, prefix in [('first', '0x0f,0x1f,0x44,0,0'),
                             ('second', '0xf3,0x0f,0x1e,0xfa,0x0f,0x1f,0x44,0,0'),
                             ('third', '0x90')]:
            source.write_text(f"""
.text
.globl {name}
.type {name},@function
{name}: .byte {prefix}
ret
.size {name},.-{name}
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
""")
            obj = work/(name+'.o')
            subprocess.check_output(('clang-18', '-c', str(source), '-o', str(obj)), text=True)
            emitted = ELF(obj)
            originals[name] = emitted.sections[next(emitted.functions())[2]].data
            if name == 'first':
                originals['first_alias'] = originals[name]
            entries.append(dict(function=name, object=str(obj), tier='trusted'))
        if retained:
            # Repeated absolute relocations describe the same pointer; the
            # final linker writes the same value for both observations.
            original=ELF(native)
            for section in original.sections:
                if section.header[1]==4 and section.name=='.rela.rodata':
                    section.data+=section.data
            original.write(native)
        output = work/'image.o'
        link(native, output, work/'tiers.csv', replacements=entries)
        image = ELF(output)
        for _, name, section, offset, size in image.functions():
            assert image.sections[section].data[offset:offset+size] == originals[name]
        assert not any('ebpfos.aot.entries' in section.name for section in image.sections)
        assert not any(image.symbol_name(symbol).startswith('ebpfos_aot_entry_')
                       and section for symbol, section in zip(image.symbols, image.symbol_sections))
        # Use the production compiler reader against the actual linked table,
        # rather than reconstructing the writer's byte layout in this test.
        main = work/'reader.cpp'
        main.write_text("""
#include <cstring>
#include "tools/componentizer/component_link/native_entry_slots.h"
extern "C" {
extern const void *const *const ebpfos_native_entry_functions;
extern const unsigned char *const ebpfos_native_entry_offsets;
extern const unsigned ebpfos_native_entry_function_count;
void first(); void second(); void third(); void fourth();
}
int main() {
 using namespace ebpfos::component_link;
 std::map<std::string, std::vector<NativeEntryGlobal>> globals = {
  {"ebpfos_native_entry_functions",{{reinterpret_cast<uint64_t>(&ebpfos_native_entry_functions),8}}},
  {"ebpfos_native_entry_offsets",{{reinterpret_cast<uint64_t>(&ebpfos_native_entry_offsets),8}}},
  {"ebpfos_native_entry_function_count",{{reinterpret_cast<uint64_t>(&ebpfos_native_entry_function_count),4}}}};
 auto sites=reservedNativeEntries(globals,[](uint64_t at,void *out,uint64_t size,NativeEntryRegion) {
  if(out)std::memcpy(out,reinterpret_cast<void *>(at),size);return true;
 });
 std::set<uint64_t> expected={reinterpret_cast<uint64_t>(first),reinterpret_cast<uint64_t>(second)+4};
""" + (' expected.insert(reinterpret_cast<uint64_t>(fourth));\n' if retained else '') + """
 return sites==expected && ebpfos_native_entry_function_count==expected.size() ? 0 : 1;
}
""")
        subprocess.check_output(('clang++-18', '-std=c++17', '-no-pie', '-I' + str(Path(__file__).resolve().parents[2]), str(main), str(output), '-o', str(work / 'reader')), text=True)
        subprocess.run([work/'reader'], check=True)



    # Packaging transports patch metadata, without a second opcode/extent
    # admission policy. These nonstandard records are read back as ELF only;
    # this diagnostic does not execute them or claim kernel acceptance.
    from tools.aot.jit import finish
    from tools.aot.elf import RELA
    transport=ELF.empty()
    text=transport.add_section('.text',b'\x90'*40,flags=6,align=8)
    helper=transport.add_section('.text.helper',b'\xc3',flags=6)
    transport.add_global('helper',helper,size=1);transport.symbols[-1][1]=0x12
    transport.add_global('root',text,size=5);transport.symbols[-1][1]=0x12
    transport.add_section('.bpf.aot.offsets',struct.pack('<5I',0,10,20,30,40))
    transport.add_section('.rela.text',b'',kind=4,link=transport.symtab,info=text,align=8,entsize=RELA.size)
    source=tmp_path/'transport.o';finished=tmp_path/'transport-finished.o';transport.write(source)
    sites=[dict(kind='alternative',insn=1,end_insn=2,replacement='90'*11,ft_flags=0,
                relocations=[dict(offset=20,type=1,symbol='external')]),
           dict(kind='jump_label',insn=0,end_insn=1,target_insn=4,key='key',key_flags=4),
           dict(kind='jump_label',insn=-1,target_insn=4,key='key',key_flags=4),
           dict(kind='static_call',insn=2,end_insn=3,key='__SCK__sample')]
    finish(source,finished,sites,owner='root',section='.init.text.root')
    emitted=ELF(finished)
    assert len(list(emitted.functions()))==2
    assert next(section.data for section in emitted.sections if section.name=='.init.text.root')==b'\x90'*40
    assert next(section.data for section in emitted.sections if section.name=='.text.helper')==b'\xc3'
    observed=subprocess.check_output(['llvm-readelf-18','--relocations','--symbols',finished],text=True)
    assert 'external' in observed and '__SCT__sample' in observed and 'key' in observed

    from tools.aot.native_sequence import merge_native
    assembly=tmp_path/'native-sequence.S'
    assembly.write_text('.comm native_storage,8,8\n.text\n.local fragment\n.type fragment,@function\nfragment: mov native_storage(%rip),%eax\nret\n.size fragment,.-fragment\n.section .note.GNU-stack,"",@progbits\n')
    native_object=tmp_path/'native-sequence.o'
    subprocess.run(['clang-18','-c',assembly,'-o',native_object],check=True)
    payload=native_object.read_bytes();native=ELF(payload)
    code=next(section.data for section in native.sections if section.name=='.text')
    transport=ELF.empty();text=transport.add_section('.text',code,flags=6,align=8)
    transport.add_global('root',text,size=len(code));transport.symbols[-1][1]=0x12
    header=struct.Struct('<IIHH7I4H4I');values=[0]*19;values[5]=header.size;values[6]=len(payload)
    record=header.pack(*values)+payload
    note=struct.pack('<4I',0,99,1,7)+struct.pack('<4I',0,len(record),len(native.sections),0)+struct.pack('<'+'I'*len(native.sections),*([0]*len(native.sections)))+record
    transport.add_section('.bpf.aot.native',note)
    merge_native(transport,owner='root')
    retained=tmp_path/'native-sequence-retained.o';transport.write(retained)
    result=ELF(retained)
    common=next(symbol for symbol in result.symbols if result.symbol_name(symbol)=='native_storage')
    assert common[3]==0xfff2 and common[4:6]==[8,8]
    source=tmp_path/'native-sequence-main.c';source.write_text('extern unsigned long native_storage;extern unsigned root(void);int main(void){native_storage=7;return root()!=7;}\n')
    executable=tmp_path/'native-sequence-check'
    subprocess.run(['clang-18','-no-pie',source,retained,'-o',executable],check=True)
    subprocess.run([executable],check=True)

    native=ELF(native_object)
    omitted=native.add_section('.unemitted',b'\0'*8,kind=3)
    symbol=next(i for i,s in enumerate(native.symbols) if native.symbol_name(s)=='native_storage')
    native.symbols[symbol][3]=omitted;native.symbols[symbol][4]=0;native.symbol_sections[symbol]=omitted
    native.write(native_object);payload=native_object.read_bytes()
    transport=ELF.empty();text=transport.add_section('.text',code,flags=6,align=8)
    transport.add_global('root',text,size=len(code));transport.symbols[-1][1]=0x12
    values[6]=len(payload);record=header.pack(*values)+payload
    note=struct.pack('<4I',0,99,1,7)+struct.pack('<4I',0,len(record),len(native.sections),0)+struct.pack('<'+'I'*len(native.sections),*([0]*len(native.sections)))+record
    transport.add_section('.bpf.aot.native',note);merge_native(transport,owner='root');transport.write(retained)
    failed=subprocess.run(['clang-18','-no-pie',source,retained,'-o',executable],capture_output=True,text=True)
    assert failed.returncode and 'native_storage' in failed.stderr


def test_identity_relocations_and_init_lifetime(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('''
int global = 9;
__attribute__((noinline)) static int local(int x) { return x + global; }
__attribute__((noinline, section(".init.text.boot")))
int boot(int x) { return local(x); }
int (*initcall)(int) __attribute__((section(".initcall1.init"))) = boot;
int regular(int x) { return local(x) + boot(x); }
''')
    native, replacement = tmp_path/'native.o', tmp_path/'replacement.o'
    subprocess.check_output(('clang-18', '-O2', '-fno-asynchronous-unwind-tables', '-ffunction-sections', '-c', str(source), '-o', str(native)), text=True)
    tiers = tmp_path/'tiers.csv'
    counts = identity(native, replacement, tiers)
    assert counts == dict(verified=0, trusted=0, native=3, replaced_sections=3, mode='identity')
    rows = list(csv.DictReader(tiers.open()))
    # Placement only: the verifier's verdict is a label the measurement
    # computes, never a byte of the image, so `--census` can no longer change
    # this record and a verifier change relinks nothing.
    assert list(rows[0]) == ['function', 'native_section', 'offset', 'size', 'replacement']
    assert {r['function']: r['replacement'] for r in rows} == {
        'regular': 'identity', 'boot': 'identity', 'local': 'identity'}
    old, new = ELF(native), ELF(replacement)
    new_functions = {name: (index, sec, offset, size)
                     for index, name, sec, offset, size in new.functions()}
    for index, name, sec, offset, size in old.functions():
        after_index, after_sec, after_offset, after_size = new_functions[name]
        assert index == after_index
        assert (offset, size) == (after_offset, after_size)
        assert not new.sections[sec].data  # discarded native section
        assert new.sections[after_sec].data == old.sections[sec].data
        assert new.sections[after_sec].name == old.sections[sec].name
    # The real native linker consumes the moved local symbols and initcall.
    main = tmp_path/'main.c'
    main.write_text('extern int regular(int); extern int (*initcall)(int);\n'
                    'int main(void) { return regular(3) == 24 && initcall(2) == 11 ? 0 : 1; }\n')
    binary = tmp_path/'linked'
    subprocess.check_output(('clang-18', str(main), str(replacement), '-o', str(binary)), text=True)
    subprocess.run([binary], check=True)
    # The table is loaded read-only, and can be found without runtime code.
    sections = subprocess.check_output(('llvm-readelf-18', '-SW', str(replacement)), text=True)
    assert '.rodata.ebpfos.aot.tiers' in sections
    symbols = subprocess.check_output(('llvm-nm-18', str(replacement)), text=True)
    assert '__ebpfos_aot_tiers_start' in symbols
    # Export merging must keep the owning unit's body and storage even when
    # a provider's debug identity and initializer disagree. LLVM links it.
    provider = tmp_path/'provider.c'
    provider.write_text('int global=99;\n'
        '__attribute__((noinline)) static int local(int x) { return x-100; }\n'
        'int added(int x) { return local(x)+global; }\n')
    base_ir, provider_ir, joined = [tmp_path/name for name in ('base.bc','provider.bc','joined.bc')]
    for before, after in [(source,base_ir),(provider,provider_ir)]:
        subprocess.run(['clang-18','-O0','-emit-llvm','-c',before,'-o',after],check=True)
    names=tmp_path/'exports.txt';names.write_text('added\nadded\n')
    merger=toolchain.path('test-native_set-merge_provider_exports',jobs=4)
    subprocess.run([merger,base_ir,provider_ir,names,joined],check=True)
    main.write_text('extern int regular(int); extern int added(int);\n'
        'int main(void) { return regular(3)==24 && added(3)==21 ? 0 : 1; }\n')
    subprocess.run(['clang-18',main,joined,'-o',binary],check=True)
    subprocess.run([binary],check=True)

def test_a_verdict_change_leaves_the_linked_placement_identical(tmp_path):
    """A verifier change must relink nothing (docs/design/changes.md:175).

    Two links from one source, whose admission reports differ only in the
    verdict: every definition trusted, against every one verified. The
    placement table the image carries is the same bytes, so the verdict is a
    label and the image it labels does not move.
    """
    source = tmp_path/'source.c'
    source.write_text('''
__attribute__((noinline)) int first(int x) { return x + 1; }
__attribute__((noinline)) int second(int x) { return x + 2; }
__attribute__((noinline)) int third(int x) { return first(x) + second(x); }
''')
    native = tmp_path/'native.o'
    subprocess.check_output(('clang-18', '-O2', '-ffunction-sections',
                             '-fno-asynchronous-unwind-tables', '-c', str(source),
                             '-o', str(native)), text=True)
    def entries(tier):
        return [dict(function=name, object=native, tier=tier, section='.text.'+name)
                for name in ('first', 'second', 'third')]
    tables = {}
    for tier in ('trusted', 'verified'):
        output, record = tmp_path/(tier+'.o'), tmp_path/(tier+'.csv')
        counts = link(native, output, record, replacements=entries(tier))
        assert counts[tier] == 3 and counts['native'] == 0
        table, = [section.data for section in ELF(output).sections
                  if section.name == '.rodata.ebpfos.aot.tiers']
        tables[tier] = table
    assert tables['trusted'] == tables['verified']
    assert tables['trusted'].split(b'\n')[0] == b'function,native_section,offset,size,replacement'

def test_extended_section_indices(tmp_path):
    # BTF.ext records may carry trailing fields. Consume the declared stride
    # while retaining the known offset/type prefix and section order.
    from tools.aot.elf import btf_extensions
    names=b'\0.text\0'
    btf=struct.pack('<HBBIIIII',0xeb9f,1,0,24,0,0,0,len(names))+names
    records=struct.pack('<III',12,1,2)+struct.pack('<IIIIII',0,5,99,8,6,100)
    extended=struct.pack('<HBBIIIII',0xeb9f,1,0,24,0,len(records),0,0)+records
    assert btf_extensions(extended,btf,{5:50,6:60})==[('func',b'.text'.hex(),[[0,50],[8,60]])]
    source, native = tmp_path/'source.c', tmp_path/'native.o'
    source.write_text('int ordinary(void) { return 3; }')
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(native)), text=True)
    elf = ELF(native)
    while len(elf.sections) < 0xff00:
        elf.add_section('.empty', b'')
    selected = {sec for _, _, sec, _, _ in elf.functions()}
    elf.move_sections(selected)
    elf.add_absolute('__fixture_absolute', 0xfedcba9876543210)
    elf.symbols[-1][2] = 0x80  # retain reserved st_other bits as wire data
    output = tmp_path/'extended.o'
    elf.write(output)
    reread = ELF(output)
    absolute, = [symbol for symbol in reread.symbols if reread.symbol_name(symbol) == '__fixture_absolute']
    assert absolute[2] == 0x80 and absolute[3] == 0xfff1 and absolute[4] == 0xfedcba9876543210
    assert all(sec >= 0xff00 for _, _, sec, _, _ in reread.functions())
    subprocess.check_output(('ld.lld-18', '-r', str(output), '-o', str(tmp_path / 'relinked.o')), text=True)


    # Pool records may point at resident mutable data, in either pointer
    # width and either ELF relocation encoding. Link and execute both forms.
    from tools.aot.constant_pools import pool
    from tools.aot.elf import RELA
    for encoding in (4,9):
        data=ELF.empty();data.header[2]=247
        constant=data.add_section('.rodata.constant',struct.pack('<qII',8,0,0x7abc1234),flags=2,align=8)
        resident=data.add_section('.data.resident',b'\0'*16,flags=3,align=8)
        data.add_global('resident',resident,size=16);data.symbols[-1][1]=0x11
        data.add_section('.BPF.aot.pools',b'.rodata.constant\0fixture_pool\0')
        relocations=(RELA.pack(0,(1<<32)|2,8)+RELA.pack(8,(1<<32)|3,0) if encoding==4 else
                     struct.pack('<QQQQ',0,(1<<32)|2,8,(1<<32)|3))
        data.add_section(('.rela' if encoding==4 else '.rel')+'.rodata.constant',relocations,
                         kind=encoding,link=data.symtab,info=constant,align=8,entsize=24 if encoding==4 else 16)
        original=tmp_path/f'pool-{encoding}.o';sidecar=tmp_path/f'pool-{encoding}-native.o'
        data.write(original)
        assert pool(original,tmp_path/f'pool-{encoding}-program.o',sidecar)
        source.write_text('#include <assert.h>\n#include <stdint.h>\n'
          'long resident[2]={19,23};extern struct {long *pointer;unsigned low,padding;} fixture_pool;\n'
          'int main(void){assert(fixture_pool.pointer==&resident[1]&&*fixture_pool.pointer==23);\n'
          'assert(fixture_pool.low==(uint32_t)(uintptr_t)resident&&fixture_pool.padding==0x7abc1234);\n'
          'resident[1]=29;assert(*fixture_pool.pointer==29);return 0;}\n')
        binary=tmp_path/f'pool-{encoding}-run'
        subprocess.run(['clang-18','-no-pie',source,sidecar,'-o',binary],check=True)
        # Cross-pool records keep map-local semantics: the loader copies data
        # sections verbatim (libbpf only relocates sections with instructions),
        # so a 4- or 8-byte word into another pool holds the offset, not an
        # image address. One absolute value-0 symbol per binding keeps the
        # native link S=0 so both widths resolve to the addend alone. A fresh
        # object isolates this from the resident-pointer fixture above.
        cross_elf=ELF.empty();cross_elf.header[2]=247
        strings=cross_elf.add_section('.rodata.strings',b'cross-pool\0payload\0',flags=2,align=1)
        table=cross_elf.add_section('.rodata.table',struct.pack('<I4xQ',0,0),flags=2,align=8)
        # The binding's own global is defined in .rodata.aot; the absolute
        # zero symbol must carry a distinct name to stay one definition.
        cross_elf.add_section('.BPF.aot.pools',b'.rodata.strings\0fixture_strings\0'
            b'.rodata.table\0fixture_table\0')
        cross_elf.add_global('offset_6',strings,6);cross_elf.symbols[-1][1]=0x10
        cross_elf.add_global('offset_11',strings,11);cross_elf.symbols[-1][1]=0x10
        cross=(RELA.pack(0,(len(cross_elf.symbols)-2)<<32|3,0)
               +RELA.pack(8,(len(cross_elf.symbols)-1)<<32|2,0) if encoding==4 else
               struct.pack('<QQQQ',0,(len(cross_elf.symbols)-2)<<32|3,8,
                           (len(cross_elf.symbols)-1)<<32|2))
        cross_elf.add_section(('.rela' if encoding==4 else '.rel')+'.rodata.table',cross,
                         kind=encoding,link=cross_elf.symtab,info=table,align=8,
                         entsize=24 if encoding==4 else 16)
        cross_original=tmp_path/f'cross-{encoding}.o';cross_sidecar=tmp_path/f'cross-{encoding}-native.o'
        cross_elf.write(cross_original)
        assert pool(cross_original,tmp_path/f'cross-{encoding}-program.o',cross_sidecar)
        # Cross-pool semantics by word width: a 4-byte word holds the
        # offset into the target pool (the consumer adds the pool
        # base), while an 8-byte word is a pointer the consumer
        # dereferences, so the native link binds it to the target
        # pool's global and the value is the pool's address. A fresh
        # object isolates this from the resident-pointer fixture above.
        source.write_text('#include <assert.h>\n#include <stdint.h>\n#include <string.h>\n'
          'extern struct {unsigned low; long wide;} fixture_table;'
          'extern const char fixture_strings[22];\n'
          'int main(void){assert(fixture_table.low==6);\n'
          'assert(fixture_table.wide==(long)(fixture_strings+11));\n'
          'assert(!strcmp(fixture_strings+fixture_table.low,"pool"));\n'
          'assert(!strcmp((const char *)fixture_table.wide,"payload"));\n'
          'assert(!strcmp(fixture_strings+6,"pool"));\n'
          'assert(!strcmp(fixture_strings+11,"payload"));return 0;}\n')
        binary=tmp_path/f'cross-{encoding}-run'
        subprocess.run(['clang-18','-no-pie',source,cross_sidecar,'-o',binary],check=True)
        subprocess.run([binary],check=True)

def test_compiler_subprogram_is_linked_with_its_original_caller(tmp_path, monkeypatch):
    source = tmp_path/'source.c'
    source.write_text('int original(int x) { return x+1; }\n'
                      '__attribute__((used)) static const int secret=11;\n')
    native = tmp_path/'native.o'
    subprocess.check_output(('clang-18', '-O2', '-ffunction-sections', '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(native)), text=True)
    entries = []
    for name, body, new in [
        ('original', 'extern int outlined(int); extern const int *pool; '
                     'int original(int x) { return outlined(x)+3+*pool; }', False),
        ('outlined', 'int outlined(int x) { return x*7; }', True),
    ]:
        source.write_text(body)
        obj = tmp_path/(name+'.o')
        subprocess.check_output(('clang-18', '-O2', '-fno-pic', '-fno-pie', '-fno-addrsig', '-ffunction-sections', '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(obj)), text=True)
        entries.append(dict(function=name, object=str(obj), tier='trusted', new=new))
    source.write_text('extern const int secret; const int *pool=&secret;\n'
                      'extern int address(int) __asm__("__ebpfos_native_address_6F726967696E616C");\n'
                      'int (*callback)(int)=address;\n')
    sidecar = tmp_path/'constants.o'
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(sidecar)), text=True)
    entries[0]['data'] = str(sidecar)
    output = tmp_path/'image.o'
    from collections import Counter
    from tools.aot.btf import required_ids
    reads = Counter()
    original_init = ELF.__init__
    def counted(self, path, **kwargs):
        reads[str(path)] += 1
        original_init(self, path, **kwargs)
    loaded = {}
    with monkeypatch.context() as shared:
        shared.setattr(ELF, '__init__', counted)
        required_ids(entries, loaded_inputs=loaded)
        before = {name: ([tuple(symbol) for symbol in obj.symbols],
                         [(tuple(section.header),section.data,section.name) for section in obj.sections])
                  for name,obj in loaded.items()}
        counts = link(native, output, tmp_path/'tiers.csv', replacements=entries, loaded_inputs=loaded)
    assert all(reads[entry['object']] == 1 for entry in entries)
    assert before == {name: ([tuple(symbol) for symbol in obj.symbols],
                             [(tuple(section.header),section.data,section.name) for section in obj.sections])
                      for name,obj in loaded.items()}
    assert counts['mode'] == 'jit'
    source.write_text('extern int original(int); extern int (*callback)(int); '
                      'int main(void) { return original(4) != 42 || callback != original || callback(4) != 42; }')
    binary = tmp_path/'image'
    subprocess.check_output(('clang-18', '-no-pie', str(source), str(output), '-o', str(binary)), text=True)
    subprocess.run([binary], check=True)

    # Two private allocations with the same spelling cannot be chosen by
    # filename or order. Leave that extern for the real final linker.
    source.write_text('__attribute__((used)) static const int secret=99;')
    other = tmp_path/'other.o'
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(other)), text=True)
    ambiguous = tmp_path/'ambiguous.o'
    subprocess.check_output(('ld.lld-18', '-r', str(native), str(other), '-o', str(ambiguous)), text=True)
    link(ambiguous, output, tmp_path/'ambiguous.csv', replacements=entries)
    source.write_text('extern int original(int); int main(void) {return original(4);}')
    result = subprocess.run(['clang-18', '-no-pie', str(source), str(output),
                             '-o', str(binary)], capture_output=True, text=True)
    assert result.returncode and 'secret' in result.stderr

    source.write_text('extern int omitted; int original(int x){return x+omitted;}')
    dangling=tmp_path/'dangling.o'
    subprocess.run(['clang-18','-O2','-fno-pic','-fno-pie','-fno-addrsig','-ffunction-sections','-c',source,'-o',dangling],check=True)
    assembly=tmp_path/'omitted.S'
    assembly.write_text('.section .orc_unwind,"a",@progbits\n.globl omitted\n.type omitted,@object\nomitted: .long 7\n.size omitted,4\n.section .note.GNU-stack,"",@progbits\n')
    metadata=tmp_path/'omitted.o';subprocess.run(['clang-18','-c',assembly,'-o',metadata],check=True)
    combined=tmp_path/'dangling-with-metadata.o'
    subprocess.run(['ld.lld-18','-r',dangling,metadata,'-o',combined],check=True)
    link(native,output,tmp_path/'dangling.csv',replacements=[dict(function='original',object=str(combined),tier='trusted')])
    source.write_text('int original(int);int main(void){return original(3);}')
    result=subprocess.run(['clang-18','-no-pie',source,output,'-o',binary],capture_output=True,text=True)
    assert result.returncode and 'omitted' in result.stderr


def test_consumed_runtime_capture_removes_only_the_old_patch_operand(tmp_path):
    source, native = tmp_path/'native.S', tmp_path/'native.o'
    source.write_text('''
.section .text.changed,"ax",@progbits
.globl changed
.type changed,@function
changed: .byte 0x48,0xb8
.Lchanged: .quad 0x123456789abcdef
ret
.size changed,.-changed
.section .text.retained,"ax",@progbits
.globl retained
.type retained,@function
retained: .byte 0x48,0xb8
.Lretained: .quad 0x123456789abcdef
ret
.size retained,.-retained
.data
.globl cache
.type cache,@object
cache: .quad 27
.size cache,8
.section runtime_ptr_cache,"a",@progbits
.long .Lchanged-.
.long .Lretained-.
.section .note.GNU-stack,"",@progbits
''')
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(native)), text=True)
    source = tmp_path/'new.c'
    source.write_text('extern long cache; long changed(void) { return cache; }')
    obj = tmp_path/'jit.o'
    subprocess.check_output(('clang-18', '-O2', '-fno-pic', '-fno-pie', '-fno-addrsig', '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(obj)), text=True)
    entry = dict(function='changed', object=str(obj), tier='trusted')
    # Missing optional capture metadata remains visible without omitting the
    # compiled body. This controlled replacement reads its actual cache data.
    import json
    from tools.aot.capture_sites import bind
    prepared=tmp_path/'prepared';prepared.mkdir()
    (prepared/'preparation.csv').write_text('id,function,status\n')
    manifest=tmp_path/'manifest.json';bound=tmp_path/'bound.json';gaps=tmp_path/'gaps.csv'
    manifest.write_text(json.dumps([entry]))
    bind(native,prepared,manifest,tmp_path/'unused-compiler',bound,gaps,
         defects=tmp_path/'unused-defects.json')
    [entry]=json.loads(bound.read_text())
    assert entry['runtime_captures']==[]
    assert 'runtime_ptr_cache' in entry['runtime_capture_diagnostic']
    with gaps.open() as stream:observed=list(csv.DictReader(stream))
    assert observed[0]['function']=='changed' and observed[0]['required']=='runtime_ptr_cache'
    output = tmp_path/'image.o'
    link(native, output, tmp_path/'tiers.csv', replacements=[entry])
    source.write_text('''
#include <stdint.h>
extern long cache;
extern long changed(void), retained(void);
extern int32_t __start_runtime_ptr_cache[], __stop_runtime_ptr_cache[];
int main(void) {
    int32_t *record=__start_runtime_ptr_cache;
    return changed()!=27 || __stop_runtime_ptr_cache-record!=1 ||
           (char *)record+*record!=(char *)retained+2;
}
''')
    binary = tmp_path/'image'
    subprocess.check_output(('clang-18', '-no-pie', str(source), str(output), '-o', str(binary)), text=True)
    subprocess.run([binary], check=True)


@pytest.mark.parametrize('group', ['runtime_ptr_cache', 'runtime_shift_cache'])
def test_emitted_runtime_records_replace_native_operands(tmp_path, group):
    import json
    from tools.aot.capture_sites import bind
    from tools.aot.replace import runtime_sites

    assembly = '''
.section .init.text.changed,"ax",@progbits
.globl changed
.type changed,@function
changed: .byte 0x48,0xb8
.Lchanged: .quad 19
ret
.size changed,.-changed
.section runtime_GROUP,"a",@progbits
.long .Lchanged-.
.section .note.GNU-stack,"",@progbits
'''.replace('runtime_GROUP', group)
    source, native, jit = (tmp_path/name for name in ('source.S', 'native.o', 'jit.o'))
    source.write_text(assembly)
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(native)), text=True)
    source.write_text(assembly.replace('.quad 19', '.quad 23'))
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(jit)), text=True)
    # Saved exports can retain consumed transport metadata as PROGBITS.
    # The final linker retires it by identity, independently of payload bytes.
    image = ELF(jit)
    image.add_section('.bpf.aot.native', b'consumed transport', align=8)
    image.write(jit)
    assert runtime_sites(ELF(jit)) == {'changed': {group}}
    prepared = tmp_path/'prepared'
    prepared.mkdir()
    (prepared/'preparation.csv').write_text('id,function,status\n')
    manifest, bound = tmp_path/'manifest.json', tmp_path/'bound.json'
    manifest.write_text(json.dumps([dict(function='changed', object=str(jit), tier='trusted')]))
    # A native patch record is sufficient; there is no captured-cell source.
    bind(native, prepared, manifest, tmp_path/'unused-compiler', bound)
    entries = json.loads(bound.read_text())
    assert entries[0]['runtime_captures'] == [group]
    linked = tmp_path/'linked.o'
    # The linker also recognizes actual records independently of the binder.
    entries[0].pop('runtime_captures')
    link(native, linked, tmp_path/'tiers.csv', replacements=entries)
    image = ELF(linked)
    assert not any(s.name == '.bpf.aot.native' for s in image.sections)
    assert sum(len(s.data) for s in image.sections if s.name == group) == 4
    assert runtime_sites(image) == {'changed': {group}}
    source = tmp_path/'check.c'
    source.write_text('''
#include <stdint.h>
extern unsigned long changed(void);
extern int32_t __start_GROUP[], __stop_GROUP[];
int main(void) {
    int32_t *row=__start_GROUP;
    return changed()!=23 || __stop_GROUP-row!=1 ||
           (char *)row+*row!=(char *)changed+2;
}
'''.replace('GROUP', group))
    binary = tmp_path/'check'
    subprocess.check_output(('clang-18', '-no-pie', str(source), str(linked), '-o', str(binary)), text=True)
    subprocess.run([binary], check=True)


def test_jit_object_replaces_body_preserving_prefix_calls_and_init(tmp_path):
    source, native = tmp_path/'native.c', tmp_path/'native.o'
    source.write_text('''
int global = 9;
__attribute__((noinline, section(".init.text.target")))
int target(int x) { return x+7; }
int caller(int x) { return target(x); }
int (*initcall)(int) __attribute__((section(".initcall1.init"))) = target;
void *old_sites[] __attribute__((section("__mcount_loc"))) = { target, caller };
''')
    subprocess.check_output(('clang-18', '-O2', '-ffunction-sections', '-fpatchable-function-entry=16,16', '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(native)), text=True)
    context = tmp_path/'context.o'
    subprocess.check_output(('ld.lld-18', '-r', str(native), '-o', str(context)), text=True)
    # This native machine-code fixture exercises the ELF object interface. It
    # is a host linker diagnostic, not a JIT or verifier execution claim.
    source.write_text('extern int global; extern char __ebpfos_btf_id_struct__sample;\n'
                     '__asm__(".text\\n.space 16,0x90\\n");\n'
                     'int target(int x) { return x*2+global+(unsigned long)&__ebpfos_btf_id_struct__sample; }')
    jit = tmp_path/'jit.o'
    subprocess.check_output(('clang-18', '-O2', '-fno-pic', '-fno-pie', '-fno-addrsig', '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(jit)), text=True)
    root_offset = next(f[3] for f in ELF(jit).functions() if f[1] == 'target')
    assert root_offset > 0
    output = tmp_path/'replaced.o'
    records = tmp_path/'objects.csv'
    records.write_text('program,index,tier,error,file,bytes\n'
                       f'target,0,1,0,jit.o,{jit.stat().st_size}\n')
    tiers = tmp_path/'tiers.csv'
    from tools.aot.alternatives import erase_replacements
    clipped=ELF(context)
    original_section=next(sec for _,name,sec,_,_ in clipped.functions() if name=='target')
    original_bytes=clipped.sections[original_section].data
    erase_replacements(clipped,{original_section:[(-2,len(original_bytes)+10),(999,1002)]})
    assert clipped.sections[original_section].data==original_bytes[:-2]+b'\x90'*2
    counts = link(context, output, tiers, replacements=manifest([records]),
                  btf_ids={'__ebpfos_btf_id_struct__sample': 23})
    assert counts == dict(verified=0, trusted=1, native=1, replaced_sections=2, mode='jit')
    result = ELF(output)
    old_sites = next(s for s in result.sections if s.name == '__mcount_loc')
    assert len(old_sites.data) == 8
    function = next(f for f in result.functions() if f[1] == 'target')
    assert function[3] == 16+root_offset
    assert result.sections[function[2]].name == '.init.text.target'
    main = tmp_path/'main.c'
    main.write_text('extern int target(int), caller(int); extern int (*initcall)(int);\n'
                    'int main(void) { return target(4)==40 && caller(4)==40 && initcall(4)==40 ? 0 : 1; }')
    binary = tmp_path/'replaced'
    subprocess.check_output(('clang-18', '-no-pie', str(main), str(output), '-o', str(binary)), text=True)
    subprocess.run([binary], check=True)

    # Several manifest entries can reference one object, one data allocation
    # and a shared machine-code section. Import their definitions once.
    source.write_text('extern int global; extern char __ebpfos_btf_id_struct__sample;\n'
                     'int shared=3;\n'
                     '__attribute__((noinline)) int helper(int x){return x+shared;}\n'
                     'int target(int x){return helper(x)*2+global+(unsigned long)&__ebpfos_btf_id_struct__sample;}\n'
                     'int (*shared_pointer)(int)=helper;\n')
    subprocess.check_output(('clang-18','-O2','-fno-pic','-fno-pie','-fno-addrsig','-fno-asynchronous-unwind-tables','-c',str(source),'-o',str(jit)),text=True)
    counts=link(context,output,tiers,replacements=manifest([records]),btf_ids={'__ebpfos_btf_id_struct__sample':23})
    assert counts['trusted']==2 and counts['replaced_sections']==3
    result=ELF(output)
    assert sum(name=='helper' for _,name,_,_,_ in result.functions())==1
    assert sum(name=='target' for _,name,_,_,_ in result.functions())==1
    assert sum(result.symbol_name(symbol)=='shared' and section!=0 for symbol,section in zip(result.symbols,result.symbol_sections))==1
    main.write_text('extern int target(int),caller(int),helper(int);extern int (*initcall)(int),(*shared_pointer)(int);int main(void){return target(4)!=46 || caller(4)!=46 || initcall(4)!=46 || helper(4)!=7 || shared_pointer(4)!=7;}')
    subprocess.check_output(('clang-18','-no-pie',str(main),str(output),'-o',str(binary)),text=True)
    subprocess.run([binary],check=True)
    # A resolved short branch crosses the split, while a section-relative
    # RIP load of a function address and a normal data relocation survive.
    assembly=tmp_path/'jit.S'
    assembly.write_text('.text\n.globl helper\n.type helper,@function\nhelper:\n.Lhelper:\nmov global(%rip),%eax\nadd %edi,%eax\nret\n.size helper,.-helper\n.globl target\n.type target,@function\ntarget:\ntest %edi,%edi\nje .Lhelper\npush %rbp\nmov %rsp,%rbp\nlea .Lhelper(%rip),%rax\ncall *%rax\nadd $1,%eax\npop %rbp\nret\n.size target,.-target\n.section .note.GNU-stack,"",@progbits\n')
    subprocess.check_output(('clang-18','-c',str(assembly),'-o',str(jit)),text=True)
    link(context,output,tiers,replacements=manifest([records]))
    main.write_text('extern int target(int),caller(int),helper(int);extern int (*initcall)(int);int main(void){return target(0)!=9 || target(4)!=14 || caller(4)!=14 || initcall(4)!=14 || helper(4)!=13;}')
    subprocess.check_output(('clang-18','-no-pie',str(main),str(output),'-o',str(binary)),text=True)
    subprocess.run([binary],check=True)


def test_clang_pass_splits_special_kernel_function_sections(tmp_path):
    plugin = tmp_path/'sections.so'
    shutil.copy2(toolchain.path('function-sections.so'), plugin)
    source = tmp_path/'init.c'
    source.write_text('''
__attribute__((section(".init.text"))) int boot_a(int x) { return x+1; }
__attribute__((section(".init.text"))) int boot_b(int x) { return x+2; }
__attribute__((section(".ref.text"))) int retained(int x) { return x+5; }
__attribute__((section(".noinstr.text"))) int special(int x) { return x+3; }
int ordinary(int x) { return x+4; }
''')
    obj = tmp_path/'init.o'
    subprocess.check_output(('clang-18', '-O2', '-ffunction-sections', '-fpass-plugin=' + str(plugin), '-c', str(source), '-o', str(obj)), text=True)
    elf = ELF(obj)
    sections = {name: elf.sections[sec].name for _, name, sec, _, _ in elf.functions()}
    assert sections == dict(boot_a='.init.text.boot_a', boot_b='.init.text.boot_b',
                            retained='.ref.text.retained',
                            special='.noinstr.text.special', ordinary='.text.ordinary')


def test_objtool_recomputes_imported_sites_after_native_callers_join(tmp_path):
    tool = Path(__file__).resolve().parents[2]/'.build/kernel-x86_64/tools/objtool/objtool'
    if not tool.is_file():
        pytest.skip('configured kernel objtool is not built')
    source, native = tmp_path/'native.c', tmp_path/'native.o'
    source.write_text('__attribute__((noinline)) int target(int x) { return x+1; }\n'
                      'int native_callee(int x) { return x+9; }\n'
                      'int (*pointer)(int)=target;\n')
    subprocess.check_output(('clang-18', '-O2', '-ffunction-sections', '-fcf-protection=branch', '-fpatchable-function-entry=16,16', '-fno-asynchronous-unwind-tables', '-fno-omit-frame-pointer', '-mno-red-zone', '-mfunction-return=thunk-extern', '-c', str(source), '-o', str(native)), text=True)
    context = tmp_path/'context.o'
    subprocess.check_output(('ld.lld-18', '-r', str(native), '-o', str(context)), text=True)
    assembly, jit = tmp_path/'jit.S', tmp_path/'jit.o'
    assembly.write_text('''
.section .text.target,"ax",@progbits
.globl target
.type target,@function
target:
endbr64
push %rbp
mov %rsp,%rbp
call native_callee
leave
jmp __x86_return_thunk
.size target,.-target
.section .note.GNU-stack,"",@progbits
''')
    subprocess.check_output(('clang-18', '-c', str(assembly), '-o', str(jit)), text=True)
    options = ['--stackval', '--orc', '--ibt', '--rethunk', '--link', '--werror']
    subprocess.check_output((str(tool), *options, str(jit)), text=True)
    combined = tmp_path/'combined.o'
    image = ELF(context)
    from tools.aot.replace import replace_functions
    replace_functions(image, {'target': jit})
    image.write(combined)
    subprocess.check_output((str(tool), *options, str(combined)), text=True)
    image = ELF(combined)
    assert len(next(s.data for s in image.sections if s.name == '.return_sites')) == 8
    target_section = next(s for _, name, s, _, _ in image.functions() if name == 'target')
    seal = next(i for i, s in enumerate(image.sections) if s.name == '.ibt_endbr_seal')
    from tools.aot.replace import relocations
    assert all(image.symbol_sections[info >> 32] != target_section
               for s in image.sections if s.header[1] == 4 and s.header[7] == seal
               for _, info, _ in relocations(s))
    main = tmp_path/'main.c'
    main.write_text('extern int (*pointer)(int); int main(void) { return pointer(4)==13 ? 0 : 1; }\n'
                    '__asm__(".text\\n.globl __x86_return_thunk\\n__x86_return_thunk: ret\\n");\n')
    binary = tmp_path/'test'
    subprocess.check_output(('clang-18', '-no-pie', str(main), str(combined), '-o', str(binary)), text=True)
    subprocess.run([binary], check=True)


def test_manifest_records_all_exports_and_uses_actual_verified_export(tmp_path):
    source, native = tmp_path/'source.c', tmp_path/'native.o'
    source.write_text('int original(int x) { return x+1; }\nint other(int x) { return x+2; }')
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(native)), text=True)
    source.write_text('int original(int x) { return x+1; }')
    original = tmp_path/'original.o'
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(original)), text=True)
    source.write_text('int __wk_load_test(void) { return 0; }')
    wrapper = tmp_path/'wrapper.o'
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(wrapper)), text=True)
    records, selected = tmp_path/'objects.csv', tmp_path/'selection.csv'
    records.write_text('program,index,tier,error,file,bytes\n'
                       'p,0,1,0,original.o,0\np,1,0,0,wrapper.o,0\np,2,0,0,original.o,0\n')
    entries = manifest([records], native_image=native, selection=selected)
    assert entries == [dict(function='original', object=str(original), tier='verified'),
                       dict(function='__wk_load_test', object=str(wrapper), tier='verified',new=True)]
    rows = list(csv.DictReader(selected.open()))
    assert [row['selected'] for row in rows] == ['False', 'True', 'True']
    assert rows[1]['reason'] == 'selected original function'
    # One export may contain multiple definitions. A failed exporter row is
    # retained as a failed decision while the usable object remains available.
    records.write_text('program,index,tier,error,file,bytes\n'
                      'p,0,1,5,absent.o,0\np,1,7,0,native.o,0\n')
    entries=manifest([records],selection=selected)
    assert {entry['function'] for entry in entries}=={'original','other'}
    assert {entry['tier'] for entry in entries}=={'7'}
    rows=list(csv.DictReader(selected.open()))
    assert rows[0]['selected']=='False' and rows[0]['reason']=='export failed'


def test_compacted_bug_records_keep_native_pc_relative_users(tmp_path):
    from tools.aot.replace import replace_functions, relocations
    source, native = tmp_path/'native.S', tmp_path/'native.o'
    source.write_text('''
.section .text.target,"ax",@progbits
.globl target
.type target,@function
target:
.rept 20
nop
.endr
.Lold_return:
mov $1,%eax
ret
.size target,.-target
.section .text.keeper,"ax",@progbits
.globl keeper
.type keeper,@function
keeper:
movl $0x7badbeef,.Lbase+16(%rip)
movl .Lbase+16(%rip),%eax
ret
.size keeper,.-keeper
.section __bug_table,"aw",@progbits
.Lbase:
.long target-.,0,0
.word 1,2
.globl kept_entry
.type kept_entry,@object
kept_entry:
.long keeper-.,0,0
.word 3,4
.size kept_entry,.-kept_entry
.section .discard.annotate_insn,"",@progbits
.long .Lold_return-.
.long 8
.section .note.GNU-stack,"",@progbits
''')
    subprocess.check_output(('clang-18', '-c', str(source), '-o', str(native)), text=True)
    image = ELF(native)
    refs = next(s for s in image.sections if s.name == '.rela.text.keeper')
    assert [a for _, _, a in relocations(refs)] == [8, 12]
    assert all(image.symbols[info >> 32][1] & 15 == 3 for _, info, _ in relocations(refs))
    source = tmp_path/'jit.c'
    source.write_text('int target(void) { return 2; }')
    jit = tmp_path/'jit.o'
    subprocess.check_output(('clang-18', '-fno-addrsig', '-fno-asynchronous-unwind-tables', '-c', str(source), '-o', str(jit)), text=True)
    replace_functions(image, {'target': jit})
    combined = tmp_path/'combined.o'
    image.write(combined)
    assert len(next(s.data for s in ELF(combined).sections if s.name == '__bug_table')) == 16
    assert not next(s.data for s in ELF(combined).sections if s.name == '.discard.annotate_insn')
    main = tmp_path/'main.c'
    main.write_text('extern int target(void),keeper(void); extern unsigned kept_entry;\n'
                    'int main(void) { return target()==2 && keeper()==0x7badbeef && kept_entry==0x7badbeef ? 0 : 1; }')
    binary = tmp_path/'test'
    subprocess.check_output(('clang-18', '-no-pie', str(main), str(combined), '-o', str(binary)), text=True)
    subprocess.run([binary], check=True)

    # A retained code reference into the retired record reaches the ordinary
    # native linker as unresolved data, without being rebound to a live row.
    unavailable=ELF(native)
    refs=next(section for section in unavailable.sections if section.name=='.rela.text.keeper')
    from tools.aot.elf import RELA
    refs.data=b''.join(RELA.pack(offset,info,addend-16) for offset,info,addend in relocations(refs))
    replace_functions(unavailable,{'target':jit})
    unavailable.write(combined)
    failed=subprocess.run(['clang-18','-no-pie',main,combined,'-o',binary],capture_output=True,text=True)
    assert failed.returncode and '__ebpfos_removed_record_' in failed.stderr
