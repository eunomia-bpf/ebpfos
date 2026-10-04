#!/usr/bin/env python3
"""Emit loader-visible linkage for all maps, without changing BPF instructions.

Internalization can make live map definitions local in both ELF and BTF. Maps
are exports to libbpf, regardless of their C/LLVM linkage. Change only map
symbol binding and BTF VAR storage linkage; retain their types and sections.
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
    data = source.read_bytes()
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
    for offset in range(0, len(symbols[1]), 24):
        name, info, _, section, _, _ = struct.unpack_from("<IBBHQQ", symbols[1], offset)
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
    if not exported:
        if source != output:
            output.write_bytes(data)
        return []
    with tempfile.TemporaryDirectory(prefix="ebpfos-map-exports-") as folder:
        folder = Path(folder)
        (folder / "btf").write_bytes(btf)
        (folder / "symbols").write_text("\n".join(sorted(exported)) + "\n")
        subprocess.run(["llvm-objcopy", "--globalize-symbols=" + str(folder / "symbols"),
                        "--update-section=.BTF=" + str(folder / "btf"),
                        str(source), str(output)], check=True)
    return sorted(exported)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print("loader_map_exports=" + ",".join(normalize(args.source, args.output)))
