#!/usr/bin/env python3
"""Table-driven checks for donor-derived MOV memory portal semantics."""

from __future__ import annotations

import argparse
import copy
import pathlib
import sys


def encode(direction: str, register: int, width: int, *, base: int | None,
           index: int | None = None, scale_log2: int = 0,
           displacement: int = 0, rip_relative: bool = False) -> bytes:
    if direction not in {"load", "store"} or width not in {32, 64}:
        raise ValueError("invalid MOV memory operation")
    if not 0 <= register < 16 or base is not None and not 0 <= base < 16:
        raise ValueError("invalid MOV register")
    if index == 4 or index is not None and not 0 <= index < 16:
        raise ValueError("invalid SIB index")
    if scale_log2 not in range(4) or index is None and scale_log2:
        raise ValueError("invalid SIB scale")
    if rip_relative and (base is not None or index is not None):
        raise ValueError("inconsistent RIP-relative address")
    rex = (8 if width == 64 else 0) | ((register >> 3) << 2)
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
    result.extend((0x8B if direction == "load" else 0x89,
                   mod << 6 | (register & 7) << 3 | rm))
    if not rip_relative and rm == 4:
        result.append(scale_log2 << 6 |
                      ((index & 7) if index is not None else 4) << 3 |
                      ((base & 7) if base is not None else 5))
    if displacement_size:
        result.extend(displacement.to_bytes(displacement_size, "little", signed=True))
    return bytes(result)


def expected(direction: str, register: int, width: int, *, base: int | None,
             index: int | None, scale_log2: int, displacement: int,
             rip_relative: bool) -> dict:
    return {
        "base": base or 0, "direction": direction,
        "displacement": displacement, "has_base": base is not None,
        "has_index": index is not None, "index": index or 0,
        "op": "memory.gpr", "register": register,
        "rip_relative": rip_relative, "scale_log2": scale_log2,
        "width": width,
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
    families = {item["id"]: item for item in semantic["families"]}
    load = families["x86.mov-memory-load-gpr"]
    store = families["x86.mov-memory-store-gpr"]
    layout = {item["name"]: (item["offset"], item["size"])
              for item in semantic["semantic_engine"]["state_layout"]}
    assert semantic["semantic_engine"]["state_size"] == 304
    assert layout["external_memory_sha256"] == (144, 32)
    assert layout["memory_portal_base_u64"] == (224, 8)
    assert layout["memory_portal_size_u32"] == (232, 4)
    assert layout["memory_portal_capabilities_u32"] == (236, 4)
    assert layout["memory_arena"] == (240, 64)

    programs = set()
    cases = aliases = loads = stores = 0

    def check(raw: bytes, operation: dict) -> None:
        nonlocal aliases, cases, loads, stores
        match = page_tool.decode_instruction(raw, semantic["families"])
        assert match is not None
        family = load if operation["direction"] == "load" else store
        assert match[0] == family and match[1]["operations"] == [operation]
        instance = page_tool.semantic_instance(
            raw, family, match[1], semantic["semantic_engine"], semantic_sha)
        programs.add(instance["program_id"])
        aliases += operation["register"] in {
            operation["base"] if operation["has_base"] else -1,
            operation["index"] if operation["has_index"] else -1,
        }
        loads += operation["direction"] == "load"
        stores += operation["direction"] == "store"
        cases += 1

    displacements = (-0x80000000, -128, 0, 127, 0x7FFFFFFF)
    indexes = tuple(value for value in range(16) if value != 4)
    for direction in ("load", "store"):
        for width in (32, 64):
            for register in range(16):
                for base in range(16):
                    for displacement in displacements:
                        raw = encode(direction, register, width, base=base,
                                     displacement=displacement)
                        check(raw, expected(direction, register, width, base=base,
                                            index=None, scale_log2=0,
                                            displacement=displacement,
                                            rip_relative=False))
                    for index in indexes:
                        for scale in range(4):
                            for displacement in (-128, 0, 0x1020304):
                                raw = encode(direction, register, width, base=base,
                                             index=index, scale_log2=scale,
                                             displacement=displacement)
                                check(raw, expected(
                                    direction, register, width, base=base, index=index,
                                    scale_log2=scale, displacement=displacement,
                                    rip_relative=False))
                for index in indexes:
                    for scale in range(4):
                        raw = encode(direction, register, width, base=None, index=index,
                                     scale_log2=scale, displacement=-0x1020304)
                        check(raw, expected(direction, register, width, base=None,
                                            index=index, scale_log2=scale,
                                            displacement=-0x1020304,
                                            rip_relative=False))
                for displacement in displacements:
                    raw = encode(direction, register, width, base=None,
                                 displacement=displacement, rip_relative=True)
                    check(raw, expected(direction, register, width, base=None,
                                        index=None, scale_log2=0,
                                        displacement=displacement,
                                        rip_relative=True))

    raw = encode("store", 3, 64, base=3, index=11,
                 scale_log2=2, displacement=-128)
    family, transition = page_tool.decode_instruction(raw, semantic["families"])
    program = page_tool.proof_program(
        transition, semantic["semantic_engine"], semantic_sha)
    assert family == store
    assert page_tool.proof_program(
        program["transition"], semantic["semantic_engine"], semantic_sha) == program
    assert len(programs) < cases // 100
    assert any(item["code"] == 0x71 for item in program["insns"])
    assert any(item["code"] == 0x73 for item in program["insns"])
    assert not any(item["code"] in {0x61, 0x63, 0x79, 0x7B}
                   and item["off"] >= layout["memory_arena"][0]
                   for item in program["insns"]), "arena access is not bytewise"

    def binding(value: dict, encoded: bytes = raw, program_id: str | None = None) -> str:
        return page_tool.instance_binding(
            family["id"], encoded, value, program_id or program["id"], semantic_sha)

    commitments = {binding(transition)}
    changed = copy.deepcopy(transition)
    changed["operations"][0]["displacement"] ^= 1
    commitments.add(binding(changed))
    changed = copy.deepcopy(transition)
    changed["operations"][0]["width"] = 32
    commitments.add(binding(changed))
    changed = copy.deepcopy(transition)
    changed["operations"][0]["direction"] = "load"
    commitments.add(binding(changed))
    commitments.add(binding(transition, raw[:-1] + bytes([raw[-1] ^ 1])))
    alternate = page_tool.proof_program(
        {**transition, "rip_advance": transition["rip_advance"] + 1},
        semantic["semantic_engine"], semantic_sha)
    commitments.add(binding(transition, program_id=alternate["id"]))
    assert len(commitments) == 6

    rejected = {
        "fs-segment-base-unmodeled": b"\x64" + encode("load", 0, 32, base=3),
        "gs-segment-base-unmodeled": b"\x65" + encode("store", 0, 32, base=3),
        "operand-width-16-unmodeled": b"\x66" + encode("load", 0, 32, base=3),
        "address-size-override": b"\x67" + encode("store", 0, 32, base=3),
        "operand-width-8-unmodeled": bytes.fromhex("8a03"),
        "moffs-address-form-unmodeled": bytes.fromhex("a10000000000000000"),
        "immediate-store-unmodeled": bytes.fromhex("c70301000000"),
        "absolute-address-native-sandbox-unmodeled":
            encode("load", 0, 64, base=None, displacement=0x1000),
    }
    for reason, encoded in rejected.items():
        assert page_tool.decode_instruction(encoded, semantic["families"]) is None, reason
        excluded = page_tool.excluded_instruction(encoded, semantic["families"])
        assert excluded is not None and excluded[1] == reason
    gs_narrow = b"\x65" + encode("store", 3, 32, base=5).replace(b"\x89", b"\x88", 1)
    assert page_tool.excluded_instruction(gs_narrow, semantic["families"])[1] == \
        "gs-segment-base-unmodeled"
    for encoded in (bytes.fromhex("488bc0"), bytes.fromhex("488b04"),
                    b"\x40" + encode("load", 8, 32, base=1)):
        match = page_tool.decode_instruction(encoded, semantic["families"])
        assert match is None or match[0]["id"] not in {load["id"], store["id"]}
    assert page_tool.decode_instruction(
        encode("load", 0, 64, base=1, index=12), semantic["families"])[1][
            "operations"][0]["index"] == 12
    try:
        encode("load", 0, 64, base=1, index=4)
    except ValueError:
        pass
    else:
        raise AssertionError("RSP was accepted as a SIB index")
    print("MOV_MEMORY_FOCUSED_PASS "
          f"cases={cases} loads={loads} stores={stores} aliases={aliases} "
          f"programs={len(programs)} gprs=16 widths=32,64 offsets=1,3,7 "
          "portal=base,size,read-write-capability arena=64 bytewise=YES "
          "bindings=raw,displacement,width,direction,program-id "
          f"excluded={','.join(sorted(rejected))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
