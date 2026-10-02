#!/usr/bin/env python3
"""Audit provider BTF IDs against resolved set8 data in the same vmlinux."""

import argparse
import collections
import csv
from pathlib import Path
import re
import struct
import subprocess


SECTION = re.compile(r"^\s*\[\s*\d+\]\s+\.BTF_ids\s+\S+\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)", re.M)
SYMBOL = re.compile(r"^([0-9a-f]+)\s+([0-9a-f]+)\s+\S\s+(__BTF_ID__set8__\S+)$", re.M)


def command(*args):
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout


def membership(image):
    section = SECTION.search(command("readelf", "-SW", str(image)))
    if not section:
        raise ValueError("vmlinux lacks .BTF_ids")
    base, offset, length = (int(value, 16) for value in section.groups())
    members = collections.defaultdict(list)
    sets = 0
    with image.open("rb") as stream:
        for addr, size, name in SYMBOL.findall(command("nm", "-S", "--defined-only", str(image))):
            start, length_of_set = int(addr, 16), int(size, 16)
            if start < base or start + length_of_set > base + length:
                raise ValueError(f"set8 symbol outside .BTF_ids: {name}")
            stream.seek(offset + start - base)
            blob = stream.read(length_of_set)
            count, _ = struct.unpack_from("<II", blob)
            if length_of_set != 8 + count * 8:
                raise ValueError(f"unexpected set8 size: {name}")
            for index in range(count):
                func_id, _ = struct.unpack_from("<II", blob, 8 + index * 8)
                members[func_id].append(name.removeprefix("__BTF_ID__set8__"))
            sets += 1
    return sets, members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--imports", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sets, members = membership(args.image)
    providers = {}
    with args.imports.open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            name, func_id = row["callee"], int(row["btf_func_id"])
            if name in providers and providers[name] != func_id:
                raise ValueError(f"conflicting same-image FUNC IDs for {name}")
            providers[name] = func_id
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("callee", "btf_func_id", "set8_memberships", "sets"))
        for name, func_id in sorted(providers.items()):
            found = members.get(func_id, ())
            writer.writerow((name, func_id, len(found),
                             ",".join(sorted(found))))
    present = sum(bool(members.get(func_id)) for func_id in providers.values())
    print(f"set8_symbols={sets} providers={len(providers)} present={present} absent={len(providers)-present}")


if __name__ == "__main__":
    main()
