#!/usr/bin/env python3
"""Diagnostic retrofit of ABI debug descriptions in frozen LLVM objects.

The product rule is ebpfos-abi-debug, before LLVM code generation. This allows
an existing cut cohort to measure that metadata correction without compiling
its unchanged instructions again. The optional linkage correction follows
actual ELF function visibility. Types, prototypes, relocations, program
sections and all existing string offsets stay unchanged.
"""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from normalize_btf_ext import sections
from native_global_btf import FIXED, VARIABLE


def normalize(source, output, linkage=False):
    data = source.read_bytes()
    headers, before = sections(data)
    bindings = {}
    if linkage:
        symbol_header, symbols = before[".symtab"]
        names_header = headers[symbol_header[6]]
        names = data[names_header[4]:names_header[4] + names_header[5]]
        for offset in range(0, len(symbols), 24):
            name, info, _, section, _, _ = struct.unpack_from("<IBBHQQ", symbols, offset)
            if not section or info & 15 != 2: continue  # defined STT_FUNC
            spelling = names[name:names.index(0, name)].decode()
            binding = 0 if info >> 4 == 0 else 1
            if spelling in bindings and bindings[spelling] != binding:
                raise ValueError("ambiguous function binding")
            bindings[spelling] = binding
    if ".BTF" not in before:
        output.write_bytes(data)
        return []
    btf = bytearray(before[".BTF"][1])
    magic, version, flags, header, type_off, type_len, str_off, str_len = \
        struct.unpack_from("<HBBIIIII", btf)
    if (magic, version, flags) != (0xeb9f, 1, 0):
        raise ValueError("expected little-endian version-1 BTF")
    if header + str_off + str_len != len(btf):
        raise ValueError("expected a final BTF string table")
    strings = btf[header + str_off:]
    offset, end, ident = header + type_off, header + type_off + type_len, 1
    types = {}
    while offset < end:
        name, info, referred = struct.unpack_from("<III", btf, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        size = 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
        if offset + size > end:
            raise ValueError("truncated BTF type")
        types[ident] = (offset, kind, count, referred, name)
        offset += size
        ident += 1
    if offset != end:
        raise ValueError("misaligned BTF types")
    changes, added = [], {}
    for offset, kind, function_linkage, prototype, name in types.values():
        if kind != 12 or function_linkage == 2:  # BTF_FUNC_EXTERN
            continue
        function = strings[name:strings.index(0, name)].decode()
        if function in bindings and function_linkage != bindings[function]:
            info = struct.unpack_from("<I", btf, offset + 4)[0]
            struct.pack_into("<I", btf, offset + 4, (info & ~0xffff) | bindings[function])
            changes.append((function, "linkage:" + ("static" if bindings[function] == 0 else "global")))
        position, kind, count, _, _ = types[prototype]
        if kind != 13:
            raise ValueError("defined function has no FUNC_PROTO")
        for index in range(count):
            parameter = position + 12 + 8 * index
            name_off, type_id = struct.unpack_from("<II", btf, parameter)
            if name_off or not type_id:
                continue
            spelling = f"ebpfos_arg{index + 1}"
            if spelling not in added:
                added[spelling] = len(strings)
                strings += spelling.encode() + b"\0"
            struct.pack_into("<I", btf, parameter, added[spelling])
            changes.append((function, index + 1))
    if not changes:
        output.write_bytes(data)
        return []
    btf[header + str_off:] = strings
    struct.pack_into("<I", btf, 20, len(strings))
    with tempfile.TemporaryDirectory(prefix="abi-btf-names-") as directory:
        metadata = Path(directory) / "btf"
        metadata.write_bytes(btf)
        subprocess.run(["llvm-objcopy", "--update-section=.BTF=" + str(metadata),
                        str(source), str(output)], check=True)
    _, after = sections(output.read_bytes())
    if before.keys() != after.keys() or any(
            value[1] != after[name][1] for name, value in before.items()
            if name != ".BTF"):
        raise ValueError("metadata correction changed another ELF section")
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--linkage", action="store_true",
                        help="also agree with actual ELF function visibility")
    args = parser.parse_args()
    for name, index in normalize(args.source, args.output, args.linkage):
        print(f"abi_debug_metadata\t{name}\t{index}")
