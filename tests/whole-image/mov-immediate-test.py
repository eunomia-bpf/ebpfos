#!/usr/bin/env python3
"""Focused matrix for the declarative x86 MOV-immediate semantic family."""

from __future__ import annotations

import argparse
import copy
import pathlib
import sys


def b8(reg: int, width: int, immediate: int) -> bytes:
    rex = (0x48 if width == 64 else 0x40) | (reg >> 3)
    prefix = bytes([rex]) if rex != 0x40 else b""
    size = 8 if width == 64 else 4
    return prefix + bytes([0xB8 | (reg & 7)]) + immediate.to_bytes(size, "little")


def c7(reg: int, width: int, immediate: int) -> bytes:
    rex = (0x48 if width == 64 else 0x40) | (reg >> 3)
    prefix = bytes([rex]) if rex != 0x40 else b""
    return prefix + bytes([0xC7, 0xC0 | (reg & 7)]) + \
        immediate.to_bytes(4, "little")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--semantics", required=True)
    parser.add_argument("--tool", required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(pathlib.Path(args.tool).resolve().parent))
    import whole_image  # type: ignore
    import whole_image_pages as page_tool  # type: ignore

    semantic_path = pathlib.Path(args.semantics)
    semantic = page_tool.semantics(semantic_path)
    semantic_sha = whole_image.sha256_file(semantic_path)
    family = next(item for item in semantic["families"]
                  if item["id"] == "x86.mov-immediate-gpr")
    boundaries = (0, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)
    high64 = (0x1122334455667788, 0xFEDCBA9876543210)
    programs = set()
    cases = 0

    for reg in range(16):
        for width in (32, 64):
            for immediate in (*boundaries, *(high64 if width == 64 else ())):
                raw = b8(reg, width, immediate)
                match = page_tool.decode_instruction(raw, semantic["families"])
                assert match is not None and match[0] == family
                operation = match[1]["operations"][0]
                assert operation == {
                    "destination": reg, "encoded_value": immediate,
                    "encoded_width": width,
                    "extension": "identity" if width == 64 else "zero",
                    "op": "gpr.immediate", "width": width,
                }
                instance = page_tool.semantic_instance(
                    raw, family, match[1], semantic["semantic_engine"], semantic_sha)
                programs.add(instance["program_id"])
                cases += 1
            for immediate in boundaries:
                raw = c7(reg, width, immediate)
                match = page_tool.decode_instruction(raw, semantic["families"])
                assert match is not None and match[0] == family
                operation = match[1]["operations"][0]
                assert operation == {
                    "destination": reg, "encoded_value": immediate,
                    "encoded_width": 32,
                    "extension": "sign" if width == 64 else "zero",
                    "op": "gpr.immediate", "width": width,
                }
                programs.add(page_tool.semantic_instance(
                    raw, family, match[1], semantic["semantic_engine"],
                    semantic_sha)["program_id"])
                cases += 1

    first = b8(0, 64, high64[0])
    second = b8(0, 64, high64[1])
    first_match = page_tool.decode_instruction(first, semantic["families"])
    second_match = page_tool.decode_instruction(second, semantic["families"])
    assert first_match is not None and second_match is not None
    assert page_tool.proof_program(
        first_match[1], semantic["semantic_engine"], semantic_sha) == \
        page_tool.proof_program(
            second_match[1], semantic["semantic_engine"], semantic_sha)

    rejected = (
        b8(0, 32, 1)[:-1],
        b"\x66" + b8(0, 32, 1),
        b"\x40" + b8(8, 32, 1),
        bytes.fromhex("c70001000000"),
        bytes.fromhex("c7c801000000"),
    )
    assert all(page_tool.decode_instruction(raw, semantic["families"]) is None
               for raw in rejected)

    raw = b8(0, 32, 1)
    transition = page_tool.decode_instruction(raw, semantic["families"])[1]
    program = page_tool.proof_program(
        transition, semantic["semantic_engine"], semantic_sha)
    base = page_tool.instance_binding(
        family["id"], raw, transition, program["id"], semantic_sha)
    operand = copy.deepcopy(transition)
    operand["operations"][0]["encoded_value"] = 2
    width = copy.deepcopy(transition)
    width["operations"][0].update(width=64, extension="sign")
    commitments = {
        base,
        page_tool.instance_binding(family["id"], b8(0, 32, 2), transition,
                                   program["id"], semantic_sha),
        page_tool.instance_binding(family["id"], raw, operand,
                                   program["id"], semantic_sha),
        page_tool.instance_binding(family["id"], raw, width,
                                   page_tool.proof_program(
                                       width, semantic["semantic_engine"],
                                       semantic_sha)["id"], semantic_sha),
        page_tool.instance_binding(family["id"], raw, transition,
                                   "sha256:" + "f" * 64, semantic_sha),
    }
    assert len(commitments) == 5
    print("MOV_IMMEDIATE_FOCUSED_PASS "
          f"cases={cases} gprs=16 widths=32,64 boundaries=4 high64=2 "
          f"programs={len(programs)} rejected=truncated,legacy-prefix,multiple-rex,"
          "c7-memory,c7-nonzero-group bindings=raw,operand,width-extension,program-id")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
