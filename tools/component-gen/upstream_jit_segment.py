#!/usr/bin/env python3
"""Place the compiler's frozen JIT functions into the successor runtime image.

`upstream_jit_artifact.read_artifact` authenticates the native bytes the upstream
Linux verifier/JIT produced; until now nothing carried those bytes into the image
that defers to that service, so the runtime could only ever run the generated
executor over canonical BPF.  This module is the byte path: it turns the frozen
function table into one placeable `rx` segment and reports what still has to
exist before the segment may be entered.

Address-space faithful placement is the whole design constraint.  x86 JIT output
addresses its own functions with `rel32` calls and jumps, and the artifact
carries no relocation table, so the only sound way to move it is to keep every
function at its original distance from the entry.  The segment therefore
reproduces the compiler guest's address span, interior gaps included, and is
placed as a single unit: intra-program displacements survive by construction, and
nothing is rewritten.

What the segment cannot carry is absolute references.  A helper or kfunc call in
the verified program is an absolute kernel address in the compiler guest, so the
translated stream is scanned and every such site is reported.  A segment with any
of them is recorded as not enterable; this module never rewrites one, never
substitutes a target, and never marks a program ready.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
import sys
from typing import Any, Mapping, Sequence

FORMAT_VERSION = 1
TRAP = 0xCC
PAGE_BYTES = 4096
MAX_SPAN_BYTES = 64 << 20
INSTRUCTION = struct.Struct("<BBhi")
BPF_CALL = 0x85
BPF_LD_IMM64 = 0x18
BPF_PSEUDO_CALL = 1
BPF_PSEUDO_KFUNC_CALL = 2


class SegmentError(ValueError):
    pass


def fail(message: str) -> None:
    raise SegmentError(message)


def build(functions: Sequence[Any], entry_address: int, *,
          image_base: int | None = None) -> dict[str, Any]:
    """Reproduce the compiler guest's code layout as one contiguous segment."""
    if not functions:
        fail("frozen artifact has no native functions")
    # The placement must preserve each function's offset within its page, so
    # every alignment property the JIT relied on survives the move. Relative
    # displacements survive any delta; page congruence is the stricter one.
    ordered = sorted(functions, key=lambda function: function.address)
    origin = ordered[0].address
    span = ordered[-1].address + len(ordered[-1].code) - origin
    if span <= 0 or span > MAX_SPAN_BYTES:
        fail("native segment span is out of range")
    if image_base is not None and image_base % PAGE_BYTES != origin % PAGE_BYTES:
        fail("native segment base does not preserve the compiler page offset")
    buffer = bytearray([TRAP]) * span
    placed = []
    for function in ordered:
        offset = function.address - origin
        if buffer[offset:offset + len(function.code)] != \
                bytes([TRAP]) * len(function.code):
            fail("native functions overlap in the compiler layout")
        buffer[offset:offset + len(function.code)] = function.code
        placed.append({
            "compiler_address": function.address,
            "segment_offset": offset,
            "bytes": len(function.code),
            "sha256": hashlib.sha256(function.code).hexdigest(),
            **({"image_address": image_base + offset}
               if image_base is not None else {}),
        })
    if entry_address != ordered[0].address and \
            all(entry_address != function.address for function in ordered):
        fail("frozen entry address is not one of the placed functions")
    entry_offset = entry_address - origin
    return {
        "format_version": FORMAT_VERSION,
        "bytes": bytes(buffer),
        "compiler_origin": origin,
        "span_bytes": span,
        "code_bytes": sum(len(function.code) for function in ordered),
        "gap_bytes": span - sum(len(function.code) for function in ordered),
        "entry_segment_offset": entry_offset,
        "functions": placed,
        "sha256": hashlib.sha256(bytes(buffer)).hexdigest(),
        **({"image_base": image_base,
            "entry_image_address": image_base + entry_offset}
           if image_base is not None else {}),
    }


def external_dependencies(translated: bytes) -> dict[str, Any]:
    """Name what the placed code still reaches for outside itself."""
    if len(translated) % 8:
        fail("translated stream is not a whole number of instructions")
    absolute: dict[int, int] = {}
    kfunc = 0
    pseudo = 0
    pseudo_ldimm64: dict[int, int] = {}
    index = 0
    count = len(translated) // 8
    while index < count:
        opcode, registers, _, immediate = INSTRUCTION.unpack_from(
            translated, index * 8)
        source = registers >> 4
        if opcode == BPF_CALL:
            if source == BPF_PSEUDO_CALL:
                pseudo += 1
            elif source == BPF_PSEUDO_KFUNC_CALL:
                kfunc += 1
            else:
                absolute[immediate] = absolute.get(immediate, 0) + 1
        elif opcode == BPF_LD_IMM64:
            if source:
                pseudo_ldimm64[source] = pseudo_ldimm64.get(source, 0) + 1
            index += 1
        index += 1
    blockers = []
    if absolute:
        blockers.append("absolute helper call targets")
    if kfunc:
        blockers.append("kfunc call targets")
    if pseudo_ldimm64:
        blockers.append("pseudo LDIMM64 operands (maps/arena/kfunc addresses)")
    return {
        "absolute_call_targets": sorted(absolute),
        "absolute_call_sites": sum(absolute.values()),
        "kfunc_call_sites": kfunc,
        "internal_call_sites": pseudo,
        "pseudo_ldimm64_sites": dict(sorted(pseudo_ldimm64.items())),
        "entry_blocked_by": blockers,
        "self_contained": not blockers,
    }


def apply_relocations(buffer: bytearray, frozen: Any, *, compiler_origin: int,
                      image_base: int,
                      bindings: Mapping[int, int] | None = None) -> dict[str, Any]:
    """Rebind every operand the emitting kernel resolved, or refuse to claim it.

    An internal call is recomputed for the new base and must land inside the
    placed span; a helper, kfunc, arena or map operand is rewritten only to an
    address the caller supplies for exactly the value the JIT wrote. Anything
    unbound stays exactly as the verifier saw it and is reported, because a
    guessed target is worse than an unenterable segment.
    """
    bindings = dict(bindings or {})
    applied: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []
    span = len(buffer)
    for reloc in getattr(frozen, "relocations", ()):  # v2 artifacts carry none
        owner = frozen.functions[reloc.function_index]
        site = owner.address - compiler_origin + reloc.offset
        site_address = image_base + site
        entry = {"kind": reloc.kind_name, "segment_offset": site,
                 "value": reloc.value, "insn_index": reloc.insn_index}
        if reloc.kind == upstream_jit_artifact_kinds()["internal_call"]:
            target = reloc.value - compiler_origin
            if not 0 <= target < span:
                fail("internal call target lies outside the placed segment")
            displacement = target - (site + 4)
            if not -(1 << 31) <= displacement < (1 << 31):
                fail("internal call displacement does not fit after placement")
            struct.pack_into("<i", buffer, site, displacement)
            entry["displacement"] = displacement
            applied.append(entry)
            continue
        if reloc.kind == upstream_jit_artifact_kinds()["koperation_call"]:
            entry["reason"] = "the KOperation's emitter owns these bytes"
            unresolved.append(entry)
            continue
        if not reloc.width:
            entry["reason"] = "the emitted form carries no operand to rebind"
            unresolved.append(entry)
            continue
        bound = bindings.get(reloc.value)
        if bound is None:
            entry["reason"] = "no address was supplied for the value the JIT wrote"
            unresolved.append(entry)
            continue
        if reloc.kind in (upstream_jit_artifact_kinds()["helper_call"],
                          upstream_jit_artifact_kinds()["kfunc_call"]):
            displacement = bound - (site_address + 4)
            if not -(1 << 31) <= displacement < (1 << 31):
                fail("bound call target is out of rel32 range from the placement")
            struct.pack_into("<i", buffer, site, displacement)
            entry["bound_to"] = bound
            applied.append(entry)
            continue
        if reloc.width == 8:
            struct.pack_into("<Q", buffer, site, bound)
        elif reloc.width == 4:
            if bound >> 32:
                fail("bound immediate does not fit the emitted 32-bit operand")
            struct.pack_into("<I", buffer, site, bound)
        else:
            fail("unsupported operand width in the relocation table")
        entry["bound_to"] = bound
        applied.append(entry)
    return {"applied": applied, "unresolved": unresolved,
            "relocations": len(applied) + len(unresolved),
            "resolved": not unresolved}


def upstream_jit_artifact_kinds() -> Mapping[str, int]:
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import upstream_jit_artifact
    return {"helper_call": upstream_jit_artifact.RELOC_HELPER_CALL,
            "kfunc_call": upstream_jit_artifact.RELOC_KFUNC_CALL,
            "internal_call": upstream_jit_artifact.RELOC_INTERNAL_CALL,
            "pseudo_imm64": upstream_jit_artifact.RELOC_PSEUDO_IMM64,
            "arena_base": upstream_jit_artifact.RELOC_ARENA_BASE,
            "koperation_call": upstream_jit_artifact.RELOC_KOP_CALL}


def placement(frozen: Any, *, image_base: int | None = None,
              bindings: Mapping[int, int] | None = None) -> dict[str, Any]:
    """The whole consumer: bytes to place, plus what blocks entering them."""
    segment = build(frozen.functions, frozen.functions[0].address,
                    image_base=image_base)
    dependencies = external_dependencies(frozen.translated_bpf)
    body = bytearray(segment["bytes"])
    relocated = None
    if getattr(frozen, "relocations", ()):
        if image_base is None:
            fail("relocating a placement needs the address it is placed at")
        relocated = apply_relocations(
            body, frozen, compiler_origin=segment["compiler_origin"],
            image_base=image_base, bindings=bindings)
    record = {key: value for key, value in segment.items() if key != "bytes"}
    record.update({
        "artifact_sha256": frozen.sha256,
        "request_sha256": frozen.request_sha256,
        "program_id": frozen.program_id,
        "translated_bytes": len(frozen.translated_bpf),
        "dependencies": dependencies,
        # A v2 export cannot say where its absolute operands are, so its
        # placement is never enterable; a v3 export is enterable exactly when
        # every recorded operand was rebound.
        "relocation_table": relocated,
        "entry_capable": bool(relocated and relocated["resolved"]),
    })
    record["sha256"] = hashlib.sha256(bytes(body)).hexdigest()
    return {"bytes": bytes(body), "record": record}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--request", required=True)
    parser.add_argument("--artifact-sha256", required=True)
    parser.add_argument("--verifier-source-sha256", required=True)
    parser.add_argument("--jit-source-sha256", required=True)
    parser.add_argument("--image-base", type=lambda value: int(value, 0))
    parser.add_argument("--output-segment", required=True)
    parser.add_argument("--output-record", required=True)
    args = parser.parse_args(argv)
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import upstream_jit_artifact
    frozen = upstream_jit_artifact.read_artifact(
        pathlib.Path(args.artifact).read_bytes(),
        pathlib.Path(args.request).read_bytes(),
        artifact_sha256=args.artifact_sha256,
        verifier_source_sha256=args.verifier_source_sha256,
        jit_source_sha256=args.jit_source_sha256)
    result = placement(frozen, image_base=args.image_base)
    pathlib.Path(args.output_segment).write_bytes(result["bytes"])
    pathlib.Path(args.output_record).write_bytes(
        json.dumps(result["record"], indent=1, sort_keys=True).encode() + b"\n")
    record = result["record"]
    print("EBPFOS_UPSTREAM_JIT_SEGMENT functions=%d code=%d span=%d gap=%d "
          "entry_offset=%d absolute_calls=%d kfunc_calls=%d entry_capable=%s"
          % (len(record["functions"]), record["code_bytes"],
             record["span_bytes"], record["gap_bytes"],
             record["entry_segment_offset"],
             record["dependencies"]["absolute_call_sites"],
             record["dependencies"]["kfunc_call_sites"],
             record["entry_capable"]))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SegmentError as error:
        print("EBPFOS_UPSTREAM_JIT_SEGMENT_FAIL %s" % error, file=sys.stderr)
        raise SystemExit(2)
