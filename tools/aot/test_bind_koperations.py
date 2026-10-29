"""Rebind only declared KOperation ID fields, preserving ordinary scalar bits."""
import csv
import io
from pathlib import Path
import struct
import subprocess

import pytest

from tests.toolchain import libbpf
from tools.aot.bind_koperations import relocate
from tools.aot.elf import ELF

ROOT = Path(__file__).resolve().parents[2]


def test_named_ids_and_payload_fields_use_target_btf(tmp_path):
    tool = tmp_path/'ids'
    subprocess.run(['clang-18', '-O2', '-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(ROOT/'kernel/tools/include/uapi'), ROOT/'tools/aot/koperation_ids.c',
                    libbpf(), '-lelf', '-lz', '-lzstd', '-o', tool], check=True)
    target = tmp_path/'target.c'
    target.write_text('''
__attribute__((btf_decl_tag("bpf_kop_payload_id:0")))
unsigned long bpf_ebpfos_kop_fixed(void) { return 0; }
__attribute__((btf_decl_tag("bpf_kop_payload_id:8")))
unsigned long bpf_ebpfos_kop_variant(void) { return 0; }
__attribute__((btf_decl_tag("bpf_kop_payload_id:24")))
unsigned long bpf_ebpfos_kop_offset(void) { return 0; }
unsigned long bpf_ebpfos_kop_raw(void) { return 0; }
''')
    subprocess.run(['clang-18', '-O2', '-g', '-target', 'bpf', '-c', target,
                    '-o', tmp_path/'target.o'], check=True)
    result = subprocess.check_output([tool, tmp_path/'target.o'],
        input='32000\tfixed\n32001\tvariant\n32002\toffset\n32003\traw\n', text=True)
    bindings = {int(r['old_id']): {k: int(v) for k, v in r.items()}
                for r in csv.DictReader(io.StringIO(result))}
    assert [bindings[n]['payload_id_shifts'] for n in range(32000, 32004)] == [1, 256, 1 << 24, 0]
    payloads = [32000, (32001 << 8) | 3, (32002 << 24) | 0xfedabc, 32003]
    program = bytearray()
    for old, payload in zip(range(32000, 32004), payloads):
        program += struct.pack('<BBHI', 0xb7, 0x30 | (payload & 15),
                               (payload >> 4) & 65535, payload >> 20)
        program += struct.pack('<BBHI', 0x85, 0x40, 0, old)
    # The same integer in an ordinary MOV is a scalar, with no ID relocation.
    program += struct.pack('<BBHI', 0xb7, 0, 0, 32000)
    program += struct.pack('<BBHI', 0x95, 0, 0, 0)
    assembly = tmp_path/'input.S'
    assembly.write_text('.text\n.globl sample\n.type sample,@function\nsample:\n.byte '+
                        ','.join(map(str, program))+'\n.size sample,.-sample\n')
    original, bound = tmp_path/'input.o', tmp_path/'bound.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-c', assembly, '-o', original], check=True)
    assert relocate(original, bound, bindings) == 4
    code = next(s.data for s in ELF(bound, machine=247).sections if s.name == '.text')
    for index, old in enumerate(range(32000, 32004)):
        at = index*16
        payload = (code[at+1] & 15) | (struct.unpack_from('<H', code, at+2)[0] << 4) | (struct.unpack_from('<I', code, at+4)[0] << 20)
        shift = [0, 8, 24, None][index]
        expected = payloads[index] if shift is None else ((bindings[old]['new_id'] << shift) |
                    (payloads[index] & ((1 << shift)-1)))
        assert payload == expected
        assert struct.unpack_from('<I', code, at+12)[0] == bindings[old]['new_id']
    assert code[64:] == program[64:]
    malformed = {k: dict(v) for k, v in bindings.items()}
    malformed[32003]['payload_id_shifts'] = 1 << 8
    with pytest.raises(ValueError, match='declared ID codec'):
        relocate(original, tmp_path/'bad.o', malformed)
