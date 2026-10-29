"""The actual call instructions preserve a sixth argument needed afterwards."""
import os
import struct
import subprocess

import pytest
from tools.aot.elf import ELF


@pytest.mark.parametrize('indirect', [False, True])
@pytest.mark.parametrize('narrow', [False, True])
def test_native_call_clobbers(tmp_path, indirect, narrow):
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the upstream BPF target under test')
    arg = 'i32' if narrow else 'ptr'
    callee = '%target' if indirect else '@side_effect'
    target = ', ptr %target' if indirect else ''
    use = '%after = zext i32 %sixth to i64' if narrow else '%after = load i64, ptr %sixth'
    source, obj = tmp_path / 'source.ll', tmp_path / 'program.o'
    source.write_text('''target triple = "bpf"
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
declare i64 @side_effect(i64)
''' + f'''define i64 @carry(i64 %a, i64 %b, i64 %c, i64 %d, i64 %e, {arg} %sixth{target}) {{
  %value = call i64 {callee}(i64 %a)
  {use}
  %result = add i64 %value, %after
  ret i64 %result
}}
''')
    subprocess.run([codegen, '-mcpu=v4', source, '-o', obj], check=True)
    image = ELF(obj, machine=247)
    _, _, section, offset, size = next(fn for fn in image.functions() if fn[1] == 'carry')
    code = image.sections[section].data[offset:offset + size]
    instructions = list(struct.iter_unpack('<BBhi', code))
    call = next(i for i, (op, _, _, _) in enumerate(instructions) if op in [0x85, 0x8d])
    assert instructions[call][0] == (0x8d if indirect else 0x85)
    # This checks the emitted preservation, including the 32-bit alias,
    # rather than the target's implicit-definition table itself.
    assert any(op in [0xbf, 0xbc] and regs >> 4 == 12 and 6 <= regs & 15 <= 9
               for op, regs, _, _ in instructions[:call]), instructions
