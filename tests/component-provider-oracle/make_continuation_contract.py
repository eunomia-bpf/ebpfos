#!/usr/bin/env python3
"""Splice a continuation section into a real donor contract header.

The section is produced by the donor generator's own emitters, so the header
the stage is compiled against here cannot drift from the one the generator
writes.  Only the values are chosen by this script; their C form is not.
"""

from __future__ import annotations

import argparse
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools" / "component-gen"
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location(
    "target_successor_donor_contract",
    TOOLS / "target_successor_donor_contract.py")
assert SPEC is not None and SPEC.loader is not None
CONTRACT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONTRACT)

SEGMENT_OFFSET = 0x1000
PROVIDERS = 2
EDGES = 2
SESSION = bytes([0x77]) * 32


def section(manifest_bytes: int) -> str:
    text = (f"#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_OFFSET "
            f"0x{SEGMENT_OFFSET:016x}ULL\n")
    text += ("#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_ADDRESS "
             "0xffffffff90001000ULL\n")
    text += (f"#define EBPFOS_SUCCESSOR_CONTINUATION_SEGMENT_BYTES "
             f"{manifest_bytes}ULL\n")
    text += f"#define EBPFOS_SUCCESSOR_CONTINUATION_EDGES {EDGES}U\n"
    text += f"#define EBPFOS_SUCCESSOR_CONTINUATION_PROVIDERS {PROVIDERS}U\n"
    text += CONTRACT.c_u64_table(
        "ebpfos_successor_continuation_role_types",
        [0x100 + index for index in range(PROVIDERS)])
    # cmd/ebpfos-package.c rejects method id 0 (parse_methods), so a contract
    # publishing one could never be published; the fixture uses ids the real
    # parser accepts.
    text += CONTRACT.c_u64_table(
        "ebpfos_successor_continuation_method_ids",
        [index + 1 for index in range(PROVIDERS)])
    text += CONTRACT.c_digest_table(
        "ebpfos_successor_continuation_components",
        [bytes([0x10 + index]) * 32 for index in range(PROVIDERS)])
    text += CONTRACT.c_digest_table(
        "ebpfos_successor_continuation_contents",
        [bytes([0x40 + index]) * 32 for index in range(PROVIDERS)])
    text += CONTRACT.c_digest_array(
        "ebpfos_successor_continuation_session_digest", SESSION)
    text += CONTRACT.c_digest_array(
        "ebpfos_successor_continuation_contract_sha256", bytes([0x99]) * 32)
    text += CONTRACT.c_digest_array(
        "ebpfos_successor_continuation_epoch_binding", bytes([0xa5]) * 32)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--manifest-bytes", type=int, required=True)
    args = parser.parse_args()
    header = pathlib.Path(args.source).read_text(encoding="utf-8")
    if "#endif\n" not in header:
        raise SystemExit("donor contract header has no terminator")
    pathlib.Path(args.output).write_text(
        header.replace("#endif\n", section(args.manifest_bytes) + "#endif\n",
                       1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
