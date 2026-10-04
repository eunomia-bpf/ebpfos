#!/usr/bin/env python3
"""Check real BTF same-name evolution, reference IDs and embedded-value rejection."""

import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile


def fixture(path, embedded=None):
    strings = bytearray(b"\0")

    def name(text):
        offset = len(strings)
        strings.extend(text.encode() + b"\0")
        return offset

    def record(text, kind, count, size_or_type, data=b""):
        return struct.pack("<III", name(text), kind << 24 | count, size_or_type) + data

    def member(text, type_id):
        return struct.pack("<III", name(text), type_id, 0)

    types = [
        record("unsigned int", 1, 0, 4, struct.pack("<I", 32)),
        record("state", 4, 1, 4, member("value", 1)),
        record("", 2, 0, 2),
        record("state_alias", 8, 0, 2),
        record("owner", 4, 1, 8, member("child", 3)),
    ]
    if embedded == "direct":
        types.append(record("embedded", 4, 1, 4, member("child", 4)))
    elif embedded == "array":
        types += [record("", 3, 0, 0, struct.pack("<III", 4, 1, 2)),
                  record("embedded", 4, 1, 8, member("children", 6))]
    data = b"".join(types)
    path.write_bytes(struct.pack("<HBBIIIII", 0xeb9f, 1, 0, 24,
                                 0, len(data), len(data), len(strings)) + data + strings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", type=Path, required=True)
    parser.add_argument("--bpftool", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        old, new = (Path(directory) / part for part in ("old.btf", "new.btf"))
        fixture(old)
        subprocess.run([str(args.tool), str(old), "state", "state", "generation",
                        "8", str(new)], check=True, capture_output=True)
        raw = subprocess.check_output([str(args.bpftool), "-j", "btf", "dump",
                                       "file", str(new), "format", "raw"])
        types = {item["id"]: item for item in json.loads(raw)["types"]}
        assert len(types) == 6
        assert types[2]["name"] == "state" and types[2]["size"] == 16
        assert [m["name"] for m in types[2]["members"]] == ["value", "generation"]
        assert types[2]["members"][1]["bits_offset"] == 64
        assert types[2]["members"][1]["type_id"] == 6
        assert types[3]["type_id"] == types[4]["type_id"] == 2
        assert types[5]["members"][0]["type_id"] == 3
        for embedded in ("direct", "array"):
            fixture(old, embedded)
            result = subprocess.run([str(args.tool), str(old), "state", "state",
                                     "generation", "8", str(new)], capture_output=True)
            assert result.returncode != 0
            assert b"embedded source requires parent relayout" in result.stderr
    print("Same-name BTF evolution preserves references and refuses stale parents: OK")


if __name__ == "__main__":
    main()
