"""The compiler/JIT handoff retains exact x86 bytes and Linux patch records."""
import importlib.util
from pathlib import Path
import struct

from tools.aot.elf import ELF

FIXTURES = Path(__file__).with_name('fixtures')


def test_native_sequence_object(tmp_path):
    spec = importlib.util.spec_from_file_location('native_sequence_fixture',
                                                FIXTURES / 'native_sequence_object.py')
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    path = tmp_path / 'program.o'
    generator.build(path)
    assert path.read_bytes() == (FIXTURES / 'native-sequence-v1.bpf.elf').read_bytes()
    obj = ELF(path, machine=247)
    text = next(s.data for s in obj.sections if s.name == 'socket')
    assert struct.unpack_from('<BBhI', text) == (0x85, 0x50, 0, 0)
    section = next(s for s in obj.sections if s.name == '.bpf.native')
    assert section.header[2] == 0 and section.header[8] == 8
    data = section.data
    fields = struct.unpack_from('<IIHH7I4H4I', data)
    assert fields[:5] == (0x3151534e, len(data), 1, 64, 7)
    elf_offset, elf_size, bindings, binding_count, targets, target_count = fields[5:11]
    assert binding_count == target_count == 1
    assert struct.unpack_from('<HBBHH', data, bindings) == (0, 1, 64, 1, 0)
    assert struct.unpack_from('<Ii', data, targets) == (0, 1)
    nested = tmp_path / 'x86.o'
    nested.write_bytes(data[elf_offset:elf_offset + elf_size])
    native = ELF(nested)
    sections = {s.name: s for s in native.sections}
    assert sections['.text'].data.startswith(bytes.fromhex('4889f8'))  # RDI -> RAX
    assert bytes.fromhex('0faef0') in sections['.text'].data  # mfence
    assert sections['.altinstr_replacement'].data == bytes.fromhex('0faee8')
    assert len(sections['.altinstructions'].data) == 14
    assert len(sections['__jump_table'].data) == 16
    assert len(sections['__ex_table'].data) == 12
    names = {native.symbol_name(s) for s in native.symbols}
    assert {'__bpf_native_goto_0', 'native_sequence_test_key'} <= names
    for name in ('.text', '.altinstr_replacement', '.altinstructions', '__jump_table', '__ex_table'):
        assert name in sections
    for name in ('.altinstructions', '__jump_table', '__ex_table'):
        relocs = sections['.rela' + name]
        assert relocs.header[1] == 4 and len(relocs.data) >= 48
