#!/usr/bin/env python3
"""Read-only BTF parsing shared by compiler host tests."""
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[3]
from tools.componentizer.tests.test_elf_types import sections, FIXED, VARIABLE

def btf_types(path):
    btf = sections(path.read_bytes())[1]['.BTF'][1]
    _, _, _, header, type_off, type_len, str_off, _ = struct.unpack_from('<HBBIIIII', btf)
    strings, result = btf[header + str_off:], {}
    offset, end, ident = header + type_off, header + type_off + type_len, 1
    while offset < end:
        spelling, info, target = struct.unpack_from('<III', btf, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        length = FIXED[kind] * (count if kind in VARIABLE else 1)
        result[ident] = dict(name=strings[spelling:strings.index(0, spelling)].decode(),
                             kind=kind, count=count, target=target,
                             payload=btf[offset + 12:offset + 12 + length])
        offset += 12 + length
        ident += 1
    return result
