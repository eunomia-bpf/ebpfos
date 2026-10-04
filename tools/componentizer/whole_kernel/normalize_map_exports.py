#!/usr/bin/env python3
"""Emit loader-visible map symbols and relocations without changing control flow.

Internalization can make live map definitions local in both ELF and BTF. Maps
are exports to libbpf, regardless of their C/LLVM linkage. Change only map
symbol binding and BTF VAR storage linkage; retain their types and sections.
Section-relative map relocations become references to the exported map symbol,
with the relocation addend moved out of the LDIMM64 placeholder.
This also repairs objects emitted by frozen compiler pipelines.
"""

import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

from normalize_btf_ext import sections
from native_global_btf import FIXED, VARIABLE


def normalize(source, output):
    data = bytearray(source.read_bytes())
    headers, parsed = sections(data)
    maps = {i for i, header in enumerate(headers)
            if any(name in parsed and parsed[name][0] == header
                   for name in (".maps", "maps"))}
    if not maps or ".BTF" not in parsed:
        if source != output:
            output.write_bytes(data)
        return []
    symbols = parsed[".symtab"]
    names_header = headers[symbols[0][6]]
    names = data[names_header[4]:names_header[4] + names_header[5]]
    local = set()
    map_symbols = {}
    decoded = []
    for offset in range(0, len(symbols[1]), 24):
        name, info, _, section, value, _ = struct.unpack_from("<IBBHQQ", symbols[1], offset)
        decoded.append((info, section, value))
        if section in maps and info & 15 == 1:
            map_symbols[section, value] = offset // 24
        if section in maps and info == 1:  # STB_LOCAL / STT_OBJECT
            local.add(names[name:names.index(0, name)].decode())
    btf = bytearray(parsed[".BTF"][1])
    magic, version, flags, header, type_off, type_len, str_off, str_len = \
        struct.unpack_from("<HBBIIIII", btf)
    if (magic, version, flags) != (0xeb9f, 1, 0):
        raise ValueError("expected version-1 little-endian BTF")
    strings = btf[header + str_off:header + str_off + str_len]
    types = {}
    offset, end, ident = header + type_off, header + type_off + type_len, 1
    while offset < end:
        name, info, referred = struct.unpack_from("<III", btf, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        size = 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
        if offset + size > end:
            raise ValueError("truncated BTF type")
        types[ident] = (offset, kind, count,
                        strings[name:strings.index(0, name)].decode())
        offset += size
        ident += 1
    exported = set(local)
    for position, kind, count, name in types.values():
        if kind != 15 or name not in (".maps", "maps"):
            continue
        for member in range(count):
            var = struct.unpack_from("<I", btf, position + 12 + 12 * member)[0]
            var_pos, var_kind, _, var_name = types[var]
            if var_kind != 14:
                raise ValueError("map DATASEC entry is not a VAR")
            if struct.unpack_from("<I", btf, var_pos + 12)[0] == 0:
                struct.pack_into("<I", btf, var_pos + 12, 1)
                exported.add(var_name)
    # LLVM emits a local map as a section symbol plus an LDIMM64 addend.
    # Libbpf's map relocator instead selects maps by an OBJECT symbol's value;
    # leaving a SECTION reference would bind every map to offset zero.
    for rel_header, relocations in parsed.values():
        if rel_header[1] != 9 or rel_header[6] != headers.index(symbols[0]):
            continue
        target = headers[rel_header[7]]
        if not target[2] & 4:
            continue
        for position in range(0, len(relocations), 16):
            offset, info = struct.unpack_from("<QQ", relocations, position)
            sym_info, section, value = decoded[info >> 32]
            if info & 0xffffffff != 1 or sym_info & 15 != 3 or section not in maps:
                continue
            instruction = target[4] + offset
            if data[instruction] != 0x18 or offset + 16 > target[5]:
                raise ValueError("map relocation is not an LDIMM64")
            low = struct.unpack_from("<I", data, instruction + 4)[0]
            high = struct.unpack_from("<I", data, instruction + 12)[0]
            map_offset = value + low + (high << 32)
            if (section, map_offset) not in map_symbols:
                raise ValueError(f"map relocation has no map definition at {map_offset}")
            map_symbol = map_symbols[section, map_offset]
            name = struct.unpack_from("<I", symbols[1], map_symbol * 24)[0]
            exported.add(names[name:names.index(0, name)].decode())
            struct.pack_into("<Q", data, rel_header[4] + position + 8,
                             (map_symbol << 32) | 1)
            struct.pack_into("<I", data, instruction + 4, 0)
            struct.pack_into("<I", data, instruction + 12, 0)
    if not exported:
        if source != output:
            output.write_bytes(data)
        return []
    with tempfile.TemporaryDirectory(prefix="ebpfos-map-exports-") as folder:
        folder = Path(folder)
        (folder / "relocated.o").write_bytes(data)
        (folder / "btf").write_bytes(btf)
        (folder / "symbols").write_text("\n".join(sorted(exported)) + "\n")
        subprocess.run(["llvm-objcopy", "--globalize-symbols=" + str(folder / "symbols"),
                        "--update-section=.BTF=" + str(folder / "btf"),
                        str(folder / "relocated.o"), str(output)], check=True)
    return sorted(exported)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print("loader_map_exports=" + ",".join(normalize(args.source, args.output)))
