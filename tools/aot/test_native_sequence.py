"""ELF-link diagnostics for C6 metadata; execution is checked separately in KVM."""
from pathlib import Path
import struct
import subprocess

import pytest

from tools.aot.elf import ELF, RELA
from tools.aot.jit import finish
from runtime.tests.fixtures.asmjit import make_records


@pytest.mark.parametrize('pattern,table', [(0, '__jump_table'), (1, '.altinstructions'),
                                          (2, None), (3, None), (4, '__ex_table')])
def test_native_sequence_export_sections(tmp_path, pattern, table):
    make_records(tmp_path)
    record = (tmp_path / f'{pattern}.records').read_bytes()
    original = ELF(tmp_path / f'{pattern}.x86.o')
    text = next(i for i, s in enumerate(original.sections) if s.name == '.text')
    offsets = [0xffffffff] * len(original.sections)
    offsets[text] = 16
    code = bytearray(b'\xcc' * 16 + original.sections[text].data + b'\xc3')
    for index, section in enumerate(original.sections):
        if index == text or not section.header[2] & 2:
            continue
        code.extend(b'\xcc' * (-len(code) % max(section.header[8], 1)))
        offsets[index] = len(code)
        code.extend(bytes(section.header[5]) if section.header[1] == 8 else section.data)
    gotos = [len(code) - 1] if pattern == 0 else []
    note = struct.pack('<4I', 0x314a534e, 1, 1, 0)
    note += struct.pack('<4I', 0, len(record), len(offsets), len(gotos))
    note += struct.pack('<' + 'I' * len(offsets), *offsets)
    note += struct.pack('<' + 'I' * len(gotos), *gotos) + record
    image = ELF.empty()
    section = image.add_section('.text.fixture', bytes(code), flags=6, align=16)
    image.add_global('fixture', section, size=len(code))
    image.symbols[-1][1] = 0x12
    image.add_section('.rela.text.fixture', b'', kind=4, link=image.symtab,
                      info=section, align=8, entsize=RELA.size)
    image.add_section('.bpf.aot.offsets', struct.pack('<2I', 16, 16 + len(original.sections[text].data)))
    image.add_section('.bpf.aot.native', note, align=8)
    raw, output = tmp_path / 'raw.o', tmp_path / 'finished.o'
    image.write(raw)
    finish(raw, output)
    finished = ELF(output)
    assert next(s for s in finished.sections if s.name == '.bpf.aot.native').data == b''
    if pattern == 2:
        emitted = next(s for s in finished.sections if s.name == '.text.fixture')
        assert emitted.data[offsets[text]:offsets[text] + len(original.sections[text].data)] == original.sections[text].data
    if table:
        tables = [i for i, s in enumerate(finished.sections) if s.name == table]
        assert len(tables) == 1
        rela = next(s for s in finished.sections if s.header[1] == 4 and s.header[7] == tables[0])
        assert rela.data
    # Real ELF linking resolves the copied local symbols, goto labels and all
    # native PC-relative records. The native static-key name stays symbolic.
    if pattern == 0:
        key = tmp_path / 'key.s'
        key.write_text('.data\n.balign 8\n.globl asmjit_test_key\nasmjit_test_key: .quad 0,0\n')
        subprocess.run(['clang-18', '-c', key, '-o', tmp_path / 'key.o'], check=True)
        inputs = [output, tmp_path / 'key.o']
    else:
        inputs = [output]
    subprocess.run(['ld.lld-18', '-e', 'fixture', '-o', tmp_path / 'linked', *inputs], check=True)
    linked = ELF(tmp_path / 'linked', relocatable=False)
    assert next(linked.functions())[1] == 'fixture'
    if table:
        emitted = next(s for s in linked.sections if s.name == table)
        address = emitted.header[3]
        first, second = struct.unpack_from('<ii', emitted.data)
        main_text = linked.sections[next(linked.functions())[2]]
        if pattern == 0:
            assert address + first == main_text.header[3] + offsets[text] + 10
            assert address + 4 + second == main_text.header[3] + gotos[0]
            key_address = next(sym[4] for sym in linked.symbols
                               if linked.symbol_name(sym) == 'asmjit_test_key')
            assert address + 8 + struct.unpack_from('<q', emitted.data, 8)[0] == key_address
        else:
            assert address + first == main_text.header[3] + offsets[text]
            target_name = '.altinstr_replacement' if pattern == 1 else '.fixup'
            target = next(s for s in linked.sections if s.name == target_name)
            assert address + 4 + second == target.header[3]


@pytest.mark.parametrize('data_only', [False, True])
def test_native_sequence_generic_sections(tmp_path, monkeypatch, data_only):
    from runtime.tests.fixtures import asmjit

    if data_only:
        # A statement may define storage and records without emitting a single
        # inline instruction. The following statement still references it.
        monkeypatch.setattr(asmjit, 'GENERIC_ASSEMBLY', [
            asmjit.GENERIC_ASSEMBLY[0].replace('mfence\n', ''),
            asmjit.GENERIC_ASSEMBLY[1],
        ])

    asmjit.make_generic_records(tmp_path)
    blob = (tmp_path / '5.records').read_bytes()
    code, sequences, cursor = bytearray(b'\xcc' * 16), [], 0
    for insn in range(2):
        size = struct.unpack_from('<I', blob, cursor + 4)[0]
        record = blob[cursor:cursor + size]
        header = struct.unpack_from('<IIHH7I4H4I', record)
        original = ELF(record[header[5]:header[5] + header[6]])
        offsets = [0xffffffff] * len(original.sections)
        text = next(i for i, s in enumerate(original.sections) if s.name == '.text')
        offsets[text] = len(code)
        code.extend(original.sections[text].data)
        sequences.append((record, original, offsets, text))
        cursor += size
    code.append(0xc3)
    for record, original, offsets, text in sequences:
        for index, section in enumerate(original.sections):
            if index == text or not section.header[2] & 2:
                continue
            code.extend(b'\xcc' * (-len(code) % max(section.header[8], 1)))
            offsets[index] = len(code)
            code.extend(bytes(section.header[5]) if section.header[1] == 8 else section.data)
    note = struct.pack('<4I', 0x314a534e, 1, len(sequences), 0)
    for insn, (record, original, offsets, text) in enumerate(sequences):
        note += struct.pack('<4I', insn, len(record), len(offsets), 0)
        note += struct.pack('<' + 'I' * len(offsets), *offsets) + record
    image = ELF.empty()
    text = image.add_section('.text.fixture', bytes(code), flags=6, align=16)
    image.add_global('fixture', text, size=len(code))
    image.symbols[-1][1] = 0x12
    image.add_section('.rela.text.fixture', b'', kind=4, link=image.symtab,
                      info=text, align=8, entsize=RELA.size)
    image.add_section('.bpf.aot.offsets', struct.pack('<3I', 16, 19, 24))
    image.add_section('.bpf.aot.native', note, align=8)
    key = image.add_section('.data.asmjit.key', bytes(16), flags=3, align=8)
    image.add_global('asmjit_test_key', key, size=16)
    image.write(tmp_path / 'raw.o')
    finish(tmp_path / 'raw.o', tmp_path / 'finished.o')
    finished = ELF(tmp_path / 'finished.o')
    annotation = next(i for i, s in enumerate(finished.sections) if s.name == '.discard.reachable')
    assert finished.sections[annotation].header[2] == 0
    assert len(finished.sections[annotation].data) == 4
    assert any(s.header[1] == 4 and s.header[7] == annotation and s.data
               for s in finished.sections)
    assert len(next(s.data for s in finished.sections if s.name == '.text.fixture')) == len(code)
    # Exercise the production importer, which must retain a section's memory
    # extent even when its file payload is empty.
    from tools.aot.replace import replace_functions
    native = ELF.empty()
    section = native.add_section('.text.fixture', b'\xc3', flags=6)
    native.add_global('fixture', section, size=1)
    native.symbols[-1][1] = 0x12
    replace_functions(native, {'fixture': tmp_path / 'finished.o'})
    native.write(tmp_path / 'merged.o')
    subprocess.run(['ld.lld-18', '-e', 'fixture', '-o', tmp_path / 'linked',
                    tmp_path / 'merged.o'], check=True)
    linked = ELF(tmp_path / 'linked', relocatable=False)
    state = next(s for s in linked.sections if s.name == '.asmjit.state')
    helper = next(s for s in ELF(tmp_path / 'finished.o').sections
                  if s.name == '.text.asmjit.helper')
    assert state.header[2] & 3 == 3 and state.header[8] == 64
    assert state.header[1] == 8 and state.header[5] == 8
    ordered = next(s for s in linked.sections if s.name == '.asmjit.opaque')
    assert ordered.header[2] & 0x80
    assert linked.sections[ordered.header[6]].name == '.text'
    assert helper.header[2] & 4
    assert any(linked.symbol_name(sym) == 'asmjit_sequence_state' and sym[3]
               for sym in linked.symbols)
