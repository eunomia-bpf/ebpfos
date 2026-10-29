"""Native ELF/objtool controls for the JIT object's patch-record interface."""
from pathlib import Path
import struct
import subprocess

import pytest

from tools.aot.elf import ELF, RELA
from tools.aot.jit import finish, objtool

ROOT = Path(__file__).resolve().parents[2]


def fixture(tmp_path):
    source = tmp_path / 'input.S'
    source.write_text('''
.section .text.aot_sample,"ax",@progbits
.rept 16
nop
.endr
.globl aot_sample
.type aot_sample,@function
aot_sample:
endbr64
push %rbp
mov %rsp,%rbp
.Lsite0:
.byte 0x0f,0x1f,0x44,0,0
.Lsite1:
call placeholder
.Lsite2:
.byte 0x0f,0x1f,0
.Lsite3:
leave
jmp __x86_return_thunk
.size aot_sample,.-aot_sample
.section .bpf.aot.offsets,"",@progbits
.long .Lsite0-.text.aot_sample
.long .Lsite1-.text.aot_sample
.long .Lsite2-.text.aot_sample
.long .Lsite3-.text.aot_sample
.section .note.GNU-stack,"",@progbits
''')
    output = tmp_path / 'input.o'
    subprocess.run(['clang-18', '-c', source, '-o', output], check=True)
    return output


def test_native_patch_records_and_objtool(tmp_path):
    source = fixture(tmp_path)
    output = tmp_path / 'finished.o'
    sites = [dict(kind='jump_label', insn=0, target_insn=3, key='sample_key'),
             dict(kind='static_call', insn=1, key='__SCK__sample'),
             dict(kind='alternative', insn=2, end_insn=3, ft_flags=1, replacement='909090')]
    finish(source, output, sites)
    config = tmp_path / 'config'
    config.write_text('CONFIG_UNWINDER_ORC=y\nCONFIG_X86_KERNEL_IBT=y\nCONFIG_MITIGATION_RETPOLINE=y\nCONFIG_MITIGATION_RETHUNK=y\n')
    tool = ROOT / '.build/kernel-x86_64/tools/objtool/objtool'
    if not tool.is_file():
        pytest.skip('kernel objtool is not built')
    objtool(output, tool, config, tmp_path / 'objtool.json')
    native = ELF(output)
    sections = {s.name: s for s in native.sections}
    for name in ['.altinstructions', '.altinstr_replacement', '__jump_table',
                 '.static_call_sites', '.orc_unwind', '.orc_unwind_ip', '.return_sites']:
        assert name in sections
    # Let the ELF linker, rather than this writer, resolve every table field.
    definitions = tmp_path / 'targets.S'
    definitions.write_text('''
.section .text,"ax",@progbits
.globl __SCT__sample, __x86_return_thunk
__SCT__sample: ret
__x86_return_thunk: ret
.data
.p2align 3
.globl __SCK__sample, sample_key
__SCK__sample: .quad 0
sample_key: .quad 0
.section .altinstructions,"aM",@progbits,14
.long __SCT__sample-.
.long __SCT__sample-.
.long 1
.byte 1,1
''')
    subprocess.run(['clang-18', '-c', definitions, '-o', tmp_path / 'targets.o'], check=True)
    linked = tmp_path / 'linked'
    subprocess.run(['ld.lld-18', '-e', 'aot_sample', tmp_path / 'targets.o', output, '-o', linked], check=True)
    # Read the linked native ELF independently through llvm-readelf. Each raw
    # relative table field must lead to its actual linked symbol/patch address.
    headers = subprocess.check_output(['llvm-readelf-18', '-SW', linked], text=True)
    assert '__jump_table' in headers and '.static_call_sites' in headers
    raw = linked.read_bytes()
    ehdr = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    shoff, count, strings_index = ehdr[6], ehdr[12], ehdr[13]
    shdrs = [struct.unpack_from('<IIQQQQIIQQ', raw, shoff + 64 * i) for i in range(count)]
    strings = shdrs[strings_index]
    names = raw[strings[4]:strings[4]+strings[5]]
    by_name = {names[h[0]:names.index(0, h[0])].decode(): h for h in shdrs}
    symbols = subprocess.check_output(['llvm-nm-18', '-n', linked], text=True)
    addresses = {line.split()[-1]: int(line.split()[0], 16)
                 for line in symbols.splitlines() if len(line.split()) == 3}
    assert by_name['.altinstructions'][5] == 28  # two packed native 14-byte records
    jump = by_name['__jump_table']
    code, target, key = struct.unpack_from('<iiq', raw, jump[4])
    assert jump[3] + code == addresses['aot_sample'] + 8
    assert jump[3] + 4 + target == addresses['aot_sample'] + 21
    assert jump[3] + 8 + key == addresses['sample_key']


def test_refuse_short_jump_label(tmp_path):
    with pytest.raises(ValueError, match='five-byte'):
        finish(fixture(tmp_path), tmp_path/'bad.o',
               [dict(kind='jump_label', insn=2, end_insn=3, target_insn=3, key='sample_key')])


def test_noinstr_rejects_instrumented_call(tmp_path):
    output = tmp_path/'noinstr.o'
    finish(fixture(tmp_path), output, section='.noinstr.text')
    tool = ROOT/'.build/kernel-x86_64/tools/objtool/objtool'
    if not tool.is_file():
        pytest.skip('kernel objtool is not built')
    config = tmp_path/'config'
    config.write_text('CONFIG_UNWINDER_ORC=y\nCONFIG_X86_KERNEL_IBT=y\nCONFIG_MITIGATION_RETHUNK=y\n')
    with pytest.raises(subprocess.CalledProcessError):
        objtool(output, tool, config, tmp_path/'noinstr.json')
    import json
    assert 'leaves .noinstr.text section' in json.loads((tmp_path/'noinstr.json').read_text())['stderr']
