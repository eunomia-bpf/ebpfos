"""Native scalar accesses retain their width at an honest alignment of one."""
import os
import struct
import subprocess

import pytest
from tools.aot.elf import ELF


@pytest.mark.parametrize('cpu', ['v3', 'v4'])
@pytest.mark.parametrize('width', [16, 32, 64])
@pytest.mark.parametrize('volatile', [False, True])
def test_native_word_memory(tmp_path, cpu, width, volatile):
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the upstream BPF target under test')
    source, obj = tmp_path / 'word.ll', tmp_path / 'word.o'
    qualifier = 'volatile ' if volatile else ''
    source.write_text('''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
''' + f'''define i{width} @read_word(ptr %address) {{
  %value = load {qualifier}i{width}, ptr %address, align 1
  ret i{width} %value
}}
define void @write_word(ptr %address, i{width} %value) {{
  store {qualifier}i{width} %value, ptr %address, align 1
  ret void
}}
''')
    subprocess.run([codegen, '-mcpu=' + cpu, source, '-o', obj], check=True)
    image = ELF(obj, machine=247)
    expected = {'read_word': {16: 0x69, 32: 0x61, 64: 0x79}[width],
                'write_word': {16: 0x6b, 32: 0x63, 64: 0x7b}[width]}
    for _, name, section, offset, size in image.functions():
        if name not in expected:
            continue
        code = image.sections[section].data[offset:offset + size]
        # Memory instruction class 1 is LDX; class 3 is STX. A split would
        # contain several narrower accesses instead of this one word access.
        memory = [op for op, _, _, _ in struct.iter_unpack('<BBhi', code) if op & 7 in [1, 3]]
        assert memory == [expected[name]], (name, memory)
        expected.pop(name)
    assert not expected


@pytest.mark.parametrize('storage', ['sret', 'byval'])
@pytest.mark.parametrize('volatile', [False, True])
def test_native_frame_unaligned_words(tmp_path, storage, volatile):
    """Only ordinary by-value frame transfers split at their real alignment."""
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the upstream BPF target under test')
    source, obj = tmp_path/'frame.ll', tmp_path/'frame.o'
    qualifier = 'volatile ' if volatile else ''
    instruction = (f'store {qualifier}i64 %value, ptr %field, align 1\n  ret void'
                   if storage == 'sret' else
                   f'%result = load {qualifier}i64, ptr %field, align 1\n  ret i64 %result')
    source.write_text('''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
''' + f'''define {'void' if storage == 'sret' else 'i64'} @transfer(
    ptr {storage}(<{{i8, i64}}>) %address, i64 %value) {{
  %field = getelementptr i8, ptr %address, i64 1
  {instruction}
}}
''')
    if storage == 'byval' and not volatile:
        with source.open('a') as stream:
            stream.write("""
declare i64 @consume(i64, i64, i64, i64, i64, i64, i64, ptr byval([11 x i8]) align 1)
define i64 @outgoing(ptr byval([11 x i8]) align 1 %address) {
  %value = call i64 @consume(i64 1, i64 2, i64 3, i64 4, i64 5, i64 6, i64 7,
                            ptr byval([11 x i8]) align 1 %address)
  ret i64 %value
}
""")
    subprocess.run([codegen, source, '-o', obj], check=True)
    image = ELF(obj, machine=247)
    for _, name, section, offset, size in image.functions():
        if name != 'transfer':
            continue
        code = image.sections[section].data[offset:offset+size]
        accesses = [op for op, _, _, _ in struct.iter_unpack('<BBhi', code)
                    if op & 7 == (3 if storage == 'sret' else 1)]
        if volatile:
            assert accesses == [0x7b if storage == 'sret' else 0x79]
        else:
            assert accesses and all(op & 0x18 == 0x10 for op in accesses), accesses
        break
    else:
        pytest.fail('missing frame transfer')
    if storage == 'byval' and not volatile:
        for _, name, section, offset, size in image.functions():
            if name != 'outgoing':
                continue
            code = image.sections[section].data[offset:offset+size]
            stores = [(op, delta) for op, regs, delta, _ in struct.iter_unpack('<BBhi', code)
                      if op & 7 in (2, 3) and regs & 15 == 11]
            assert stores
            for op, delta in stores:
                width = {0: 4, 8: 2, 16: 1, 24: 8}[op & 24]
                assert delta % width == 0, (op, delta, width)
            break
        else:
            pytest.fail('missing outgoing record transfer')
