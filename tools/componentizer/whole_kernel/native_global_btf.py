#!/usr/bin/env python3
"""Compare linked-IR native global references with the matching image's BTF VARs."""

import argparse
import csv
from pathlib import Path
import struct
import subprocess
import tempfile


# Bytes per BTF record, or bytes per vlen entry for aggregate kinds.
FIXED = {1: 4, 2: 0, 3: 12, 4: 12, 5: 12, 6: 8, 7: 0,
         8: 0, 9: 0, 10: 0, 11: 0, 12: 0, 13: 8, 14: 4,
         15: 12, 16: 0, 17: 4, 18: 0, 19: 12}
VARIABLE = {4, 5, 6, 13, 15, 19}


def btf_variables(image):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "vmlinux.btf"
        subprocess.run(["llvm-objcopy", "--dump-section", f".BTF={path}",
                        str(image)], check=True, capture_output=True)
        data = path.read_bytes()
    magic, version, _, header, type_off, type_len, str_off, str_len = \
        struct.unpack_from("<HBBIIIII", data)
    if magic != 0xeb9f or version != 1:
        raise ValueError("not a version-1 little-endian BTF section")
    types = data[header + type_off:header + type_off + type_len]
    strings = data[header + str_off:header + str_off + str_len]
    if len(types) != type_len or len(strings) != str_len:
        raise ValueError("truncated BTF section")

    variables = {}
    offset = 0
    type_id = 1
    while offset < len(types):
        name_off, info, referred_type = struct.unpack_from("<III", types, offset)
        kind, count = (info >> 24) & 31, info & 0xffff
        if kind not in FIXED:
            raise ValueError(f"unknown BTF kind {kind} at type {type_id}")
        size = 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
        if offset + size > len(types) or name_off >= len(strings):
            raise ValueError(f"truncated BTF type {type_id}")
        if kind == 14:  # VAR
            end = strings.find(b"\0", name_off)
            if end < 0:
                raise ValueError(f"unterminated BTF name at type {type_id}")
            name = strings[name_off:end].decode()
            variables.setdefault(name, []).append((type_id, referred_type))
        offset += size
        type_id += 1
    return variables


def elf_symbols(image):
    result = subprocess.run(["llvm-nm", "--defined-only", "--format=posix",
                             str(image)], check=True, capture_output=True, text=True)
    symbols = {}
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            symbols.setdefault(parts[0], set()).add(parts[1])
    return symbols


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="exact guest vmlinux")
    parser.add_argument("uses", type=Path, help="TSV with referenced global names")
    parser.add_argument("out", type=Path)
    parser.add_argument("--column", default="operand_global",
                        help="input TSV column containing global names")
    args = parser.parse_args()
    with args.uses.open() as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if args.column not in reader.fieldnames:
            parser.error(f"input has no {args.column!r} column")
        names = {row[args.column] for row in reader if row[args.column]}
    variables = btf_variables(args.image)
    symbols = elf_symbols(args.image)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("global", "elf_kinds", "btf_var_ids", "btf_type_ids"))
        for name in sorted(names):
            records = variables.get(name, ())
            writer.writerow((name, ",".join(sorted(symbols.get(name, ()))),
                             ",".join(str(record[0]) for record in records),
                             ",".join(str(record[1]) for record in records)))


if __name__ == "__main__":
    main()
