#!/usr/bin/env python3
"""Check that BTF layout changes and exact writes affect discovery."""

import json
from pathlib import Path
import tempfile

from generate import generate


def fixture(directory, extra_field):
    layout = [{"name": "value", "type_id": 1, "bits_offset": 0}]
    if extra_field:
        layout.append({"name": "generation", "type_id": 1, "bits_offset": 32})
    path = directory / ("new.json" if extra_field else "old.json")
    path.write_text(json.dumps({"types": [
        {"id": 1, "kind": "INT", "name": "unsigned int", "size": 4,
         "encoding": "UNSIGNED"},
        {"id": 2, "kind": "STRUCT", "name": "state", "size": 8 if extra_field else 4,
         "members": layout},
        {"id": 3, "kind": "FUNC_PROTO", "name": "(anon)", "ret_type_id": 1,
         "params": [{"name": "state", "type_id": 2}]},
        {"id": 4, "kind": "FUNC", "name": "write_state", "type_id": 3},
        {"id": 5, "kind": "FUNC", "name": "read_state", "type_id": 3},
    ]}))
    return path


def main():
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        bpftool = root / "bpftool"
        bpftool.write_text('#!/bin/sh\ncat "$5"\n')
        bpftool.chmod(0o755)
        ownership = root / "ownership"
        ops = root / "ops"
        ownership.mkdir()
        ops.mkdir()
        (ownership / "unit.tsv").write_text(
            "E2IR\tfunction\tunit\twrite_state\texternal\tdirect-only\n"
            "E2IR\tfunction\tunit\tread_state\texternal\tdirect-only\n"
            "E2IR\taccess\tunit\twrite_state\tstate\tvalue\tW\texact\tfile.c:1\t-\tdef\n"
            "E2IR\taccess\tunit\tread_state\tstate\tvalue\tR\texact\tfile.c:2\t-\tuse\n"
            "E2IR\taccess\tunit\tread_state\tstate\tvalue\tW\tmay-alias\tfile.c:2\t-\tdef\n"
            "E2IR\tcall\tunit\twrite_state\tread_state\n")
        (ops / "unit.tsv").write_text(
            "PPLAN\tfunction_source\tunit\twrite_state\t/src/driver/file.c\n"
            "PPLAN\tfunction_source\tunit\tread_state\t/src/driver/file.c\n"
            "PPLAN\ttable\tunit\tstate_ops\tstruct.state_ops\t0\twrite_state\n"
            "PPLAN\ttable_use\tunit\twrite_state\tstate_ops\tstore\tstruct.state\t0\t0\t8\n")
        busybox = root / "busybox.tsv"
        busybox.write_text("function\nwrite_state\nread_state\n")
        old = generate(ownership, ops, fixture(root, False), bpftool, busybox)
        new = generate(ownership, ops, fixture(root, True), bpftool, busybox)
        assert old["summary"]["component_candidates"] == 1
        assert old["summary"]["busybox_in_one_or_more_components"] == 1
        component = old["components"][0]
        assert component["writer_functions"] == ["write_state"]
        assert component["ops_tables"][0]["symbol"] == "state_ops"
        assert component["owned_type_version"] != new["components"][0]["owned_type_version"]
        assert new["type_versions"]["state"][0]["fields"][1][0] == "generation"
    print("BTF added-field version and exact-write grouping: OK")


if __name__ == "__main__":
    main()
