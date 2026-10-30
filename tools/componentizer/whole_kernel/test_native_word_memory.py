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
