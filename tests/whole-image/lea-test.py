#!/usr/bin/env python3
"""Table-driven checks for the donor-derived x86 LEA semantic family."""

from __future__ import annotations

import argparse
import copy
import pathlib
import sys


def encode(dst: int, width: int, *, base: int | None, index: int | None = None,
           scale_log2: int = 0, displacement: int = 0,
           rip_relative: bool = False) -> bytes:
    if index == 4 or not 0 <= dst < 16 or base is not None and not 0 <= base < 16:
        raise ValueError("unencodable LEA register")
    if index is not None and not 0 <= index < 16 or scale_log2 not in range(4):
        raise ValueError("unencodable LEA index")
    if index is None and scale_log2 or rip_relative and (base is not None or index is not None):
        raise ValueError("inconsistent LEA address")
    rex = (8 if width == 64 else 0) | ((dst >> 3) << 2)
    if rip_relative:
        mod, rm, displacement_size = 0, 5, 4
    else:
        sib = index is not None or base is None or base & 7 == 4
        if base is None:
            mod, displacement_size = 0, 4
        elif displacement == 0 and base & 7 != 5:
            mod, displacement_size = 0, 0
        elif -128 <= displacement <= 127:
            mod, displacement_size = 1, 1
        else:
            mod, displacement_size = 2, 4
        rm = 4 if sib else base & 7
        if base is not None:
            rex |= base >> 3
        if index is not None:
            rex |= (index >> 3) << 1
    result = bytearray([0x40 | rex] if rex else [])
    result.extend((0x8D, mod << 6 | (dst & 7) << 3 | rm))
    if not rip_relative and rm == 4:
        result.append(scale_log2 << 6 |
                      ((index & 7) if index is not None else 4) << 3 |
                      ((base & 7) if base is not None else 5))
    if displacement_size:
        result.extend(displacement.to_bytes(displacement_size, "little", signed=True))
    return bytes(result)


def expected(dst: int, width: int, *, base: int | None, index: int | None,
             scale_log2: int, displacement: int, rip_relative: bool) -> dict:
    return {
        "base": base or 0, "destination": dst, "displacement": displacement,
        "has_base": base is not None, "has_index": index is not None,
        "index": index or 0, "op": "gpr.effective-address",
        "rip_relative": rip_relative, "scale_log2": scale_log2, "width": width,
    }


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
    family = next(item for item in semantic["families"] if item["id"] == "x86.lea-gpr")
    programs = set()
    cases = aliases = 0

    def check(raw: bytes, operation: dict) -> None:
        nonlocal aliases, cases
        match = page_tool.decode_instruction(raw, semantic["families"])
        assert match is not None and match[0] == family
        assert match[1]["operations"] == [operation]
        instance = page_tool.semantic_instance(
            raw, family, match[1], semantic["semantic_engine"], semantic_sha)
        programs.add(instance["program_id"])
        aliases += operation["destination"] in {
            operation["base"] if operation["has_base"] else -1,
            operation["index"] if operation["has_index"] else -1,
        }
        cases += 1

    displacements = (-0x80000000, -128, 0, 127, 0x7FFFFFFF)
    indexes = tuple(reg for reg in range(16) if reg != 4)
    for width in (32, 64):
        for dst in range(16):
            for base in range(16):
                for displacement in displacements:
                    raw = encode(dst, width, base=base, displacement=displacement)
                    check(raw, expected(dst, width, base=base, index=None,
                                        scale_log2=0, displacement=displacement,
                                        rip_relative=False))
                for index in indexes:
                    for scale_log2 in range(4):
                        for displacement in (-128, 0, 0x1020304):
                            raw = encode(dst, width, base=base, index=index,
                                         scale_log2=scale_log2,
                                         displacement=displacement)
                            check(raw, expected(dst, width, base=base, index=index,
                                                scale_log2=scale_log2,
                                                displacement=displacement,
                                                rip_relative=False))
            for index in indexes:
                for scale_log2 in range(4):
                    raw = encode(dst, width, base=None, index=index,
                                 scale_log2=scale_log2, displacement=-0x1020304)
                    check(raw, expected(dst, width, base=None, index=index,
                                        scale_log2=scale_log2,
                                        displacement=-0x1020304, rip_relative=False))
            for displacement in displacements:
                raw = encode(dst, width, base=None, displacement=displacement)
                check(raw, expected(dst, width, base=None, index=None,
                                    scale_log2=0, displacement=displacement,
                                    rip_relative=False))
                raw = encode(dst, width, base=None, displacement=displacement,
                             rip_relative=True)
                check(raw, expected(dst, width, base=None, index=None,
                                    scale_log2=0, displacement=displacement,
                                    rip_relative=True))

    raw = encode(3, 64, base=3, index=11, scale_log2=2, displacement=-128)
    match = page_tool.decode_instruction(raw, semantic["families"])
    assert match is not None
    transition = match[1]
    program = page_tool.proof_program(
        transition, semantic["semantic_engine"], semantic_sha)
    assert any(insn["code"] == 0x57 and insn["imm"] == 0xC0F0
               for insn in program["insns"]), "RIP shape does not reject base nibble"
    alternate_displacement = copy.deepcopy(transition)
    alternate_displacement["operations"][0]["displacement"] = 127
    assert program == page_tool.proof_program(
        alternate_displacement, semantic["semantic_engine"], semantic_sha)
    commitments = {
        page_tool.instance_binding(family["id"], raw, transition,
                                   program["id"], semantic_sha),
        page_tool.instance_binding(family["id"], raw, alternate_displacement,
                                   program["id"], semantic_sha),
        page_tool.instance_binding(family["id"], raw[:-1] + b"\x7f", transition,
                                   program["id"], semantic_sha),
        page_tool.instance_binding(family["id"], raw, transition,
                                   "sha256:" + "f" * 64, semantic_sha),
    }
    flags = copy.deepcopy(transition)
    flags["operations"][0].update(has_index=False, index=0, scale_log2=0)
    commitments.add(page_tool.instance_binding(
        family["id"], raw, flags,
        page_tool.proof_program(flags, semantic["semantic_engine"], semantic_sha)["id"],
        semantic_sha))
    assert len(commitments) == 5

    rejected = (
        bytes.fromhex("678d0449"),             # address-size override
        b"\x66" + encode(0, 32, base=1),      # operand-size override
        b"\x40" + encode(8, 32, base=1),      # multiple REX
        bytes.fromhex("488dc0"),               # ModRM register source
        bytes.fromhex("488d04"),               # truncated SIB
        bytes.fromhex("488d05000000"),         # truncated disp32
        bytes.fromhex("488b00"),               # non-LEA opcode
    )
    assert all((match := page_tool.decode_instruction(
        item, semantic["families"])) is None or match[0] != family
        for item in rejected)
    excluded = page_tool.excluded_instruction(rejected[0], semantic["families"])
    assert excluded is not None and excluded == (family, "address-size-override")
    assert page_tool.excluded_instruction(bytes.fromhex("c9"), semantic["families"]) is None
    try:
        encode(0, 64, base=1, index=4)
    except ValueError:
        pass
    else:
        raise AssertionError("RSP was accepted as a SIB index")
    assert page_tool.decode_instruction(
        encode(0, 64, base=1, index=12), semantic["families"])[1]["operations"][0][
            "index"] == 12
    print("LEA_FOCUSED_PASS "
          f"cases={cases} aliases={aliases} gprs=16 widths=32,64 "
          f"programs={len(programs)} excluded_address_size=1/4 "
          "bindings=raw,displacement,shape,program-id memory=NOT_READ flags=PRESERVED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
