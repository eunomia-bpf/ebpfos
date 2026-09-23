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
# The emitter pads some jump targets with emit_align(16) relative to its own
# image start, but the JIT allocator randomises that start to a 4-byte residue,
# so those targets are not 16-aligned in absolute terms even in the producing
# kernel. Alignment is therefore a performance property here, not a correctness
# one: displacements survive any move. The residue is recorded so a consumer can
# keep it when it can, and never used to refuse a placement.
IMAGE_ALIGNMENT = 16
MAX_SPAN_BYTES = 64 << 20
INSTRUCTION = struct.Struct("<BBhi")
BPF_CALL = 0x85
BPF_TAIL_CALL = 0x8c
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
    # Relative displacements survive any move. What a move can cost is the
    # emitter's 16-byte target padding, which is reported rather than enforced.
    ordered = sorted(functions, key=lambda function: function.address)
    origin = ordered[0].address
    span = ordered[-1].address + len(ordered[-1].code) - origin
    if span <= 0 or span > MAX_SPAN_BYTES:
        fail("native segment span is out of range")
    alignment_preserved = image_base is None or \
        image_base % IMAGE_ALIGNMENT == origin % IMAGE_ALIGNMENT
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
        "emitter_alignment_preserved": alignment_preserved,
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


def dead_pseudo_map_load(translated: bytes, index: int) -> bool:
    """Recognize a map load overwritten on its sole straight-line exit."""
    count = len(translated) // 8
    if index < 1 or index >= count:
        return False
    code, registers, _, _ = INSTRUCTION.unpack_from(
        translated, (index - 1) * 8)
    continuation = INSTRUCTION.unpack_from(translated, index * 8)
    if (code != BPF_LD_IMM64 or registers >> 4 != 1 or
            continuation[:3] != (0, 0, 0)):
        return False
    destination = registers & 15
    for position in range(index + 1, count):
        code, registers, _, _ = INSTRUCTION.unpack_from(
            translated, position * 8)
        dst, src = registers & 15, registers >> 4
        if code in (0xb4, 0xb7):  # MOV32/MOV64 immediate
            if dst == destination:
                return True
        elif code in (0xbc, 0xbf, 0x61, 0x69, 0x71, 0x79):
            # MOV register or LDX reads src and overwrites dst.
            if src == destination:
                return False
            if dst == destination:
                return True
        else:
            return False
    return False


def apply_relocations(buffer: bytearray, frozen: Any, *, compiler_origin: int,
                      image_base: int,
                      bindings: Mapping[int, int] | None = None,
                      symbols: Mapping[str, int] | None = None) -> dict[str, Any]:
    """Rebind every operand the emitting kernel resolved, or refuse to claim it.

    An internal call is recomputed for the new base and must land inside the
    placed span; a helper, kfunc, arena or map operand is rewritten only to an
    address the caller supplies for exactly the value the JIT wrote. Anything
    unbound stays exactly as the verifier saw it and is reported, because a
    guessed target is worse than an unenterable segment.
    """
    bindings = dict(bindings or {})
    symbols = dict(symbols or {})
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
        if reloc.kind == upstream_jit_artifact_kinds()[
                "koperation_position_independent"]:
            # The emitter that owns these bytes says they carry no address, so
            # the move leaves them alone.
            entry["reason"] = None
            entry["position_independent"] = True
            applied.append(entry)
            continue
        if reloc.kind == upstream_jit_artifact_kinds()["koperation_call"]:
            entry["reason"] = "the KOperation's emitter owns these bytes"
            unresolved.append(entry)
            continue
        if reloc.kind == upstream_jit_artifact_kinds()["undescribed"]:
            # The emitting kernel said it wrote something this table does not
            # describe. Nothing downstream may assume the rest is complete.
            entry["reason"] = "the emitting build wrote bytes it cannot describe"
            unresolved.append(entry)
            continue
        if not reloc.width:
            entry["reason"] = "the emitted form carries no operand to rebind"
            unresolved.append(entry)
            continue
        # A recorded name is the portable binding; the address it had in the
        # emitting kernel is only a fallback for values that have no name.
        name = getattr(reloc, "symbol", "")
        bound = symbols.get(name) if name else None
        if bound is not None:
            entry["bound_by_symbol"] = name
        else:
            bound = bindings.get(reloc.value)
        if (bound is None and
                reloc.width == 8 and
                reloc.kind == upstream_jit_artifact_kinds()["pseudo_imm64"] and
                dead_pseudo_map_load(frozen.translated_bpf, reloc.insn_index)):
            # The verifier needs this reachable map load to associate its
            # arena, but its value is overwritten before any BPF use.  The
            # upstream JIT's unchanged movabs cannot affect execution.
            entry["unobservable"] = True
            applied.append(entry)
            continue
        if bound is None:
            if name:
                entry["symbol"] = name
            entry["reason"] = ("no address was supplied for %s" % name) if name \
                else "no address was supplied for the value the JIT wrote"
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
        if reloc.kind == upstream_jit_artifact_kinds()["arena_user_base"]:
            # cast_user ORs only the high half; the low half comes from the
            # 32-bit arena offset the program already holds.
            if reloc.width != 4:
                fail("arena user base operand is not the emitted 32-bit half")
            struct.pack_into("<I", buffer, site, (bound >> 32) & 0xffffffff)
            entry["bound_to"] = bound
            entry["written"] = (bound >> 32) & 0xffffffff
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
            "koperation_call": upstream_jit_artifact.RELOC_KOP_CALL,
            "arena_user_base": upstream_jit_artifact.RELOC_ARENA_USER_BASE,
            "percpu_offset": upstream_jit_artifact.RELOC_PERCPU_OFFSET,
            "private_stack": upstream_jit_artifact.RELOC_PRIV_STACK,
            "undescribed": upstream_jit_artifact.RELOC_UNDESCRIBED,
            "thunk_jump": upstream_jit_artifact.RELOC_THUNK_JUMP,
            "koperation_position_independent":
                upstream_jit_artifact.RELOC_KOP_CALL_PIC}


def unsupported_classes(translated: bytes) -> list[str]:
    """Instruction classes whose lowering embeds operands nothing records.

    A tail call's target array and counter are addresses the emitting kernel
    baked in, and no table names them, so a program containing one cannot be
    placed however many relocations resolve.
    """
    found = []
    index = 0
    count = len(translated) // 8
    while index < count:
        opcode, registers, _, _ = INSTRUCTION.unpack_from(translated, index * 8)
        if opcode == BPF_TAIL_CALL:
            found.append("tail call")
            break
        if opcode == BPF_LD_IMM64:
            index += 1
        index += 1
    return found


def exception_table(frozen: Any, *, compiler_origin: int, image_base: int) \
        -> list[dict[str, Any]]:
    """Carry each fault fixup to the address the placed code will fault at."""
    entries = []
    for exception in getattr(frozen, "exceptions", ()):
        owner = frozen.functions[exception.function_index]
        offset = owner.address - compiler_origin + exception.insn_offset
        entries.append({
            "segment_offset": offset,
            "faulting_address": image_base + offset,
            "fixup": exception.fixup,
            "data": exception.data,
            "function_index": exception.function_index,
        })
    return entries


def placement(frozen: Any, *, image_base: int | None = None,
              bindings: Mapping[int, int] | None = None,
              symbols: Mapping[str, int] | None = None,
              fault_table_sink: bool = False) -> dict[str, Any]:
    """The whole consumer: bytes to place, plus what blocks entering them."""
    segment = build(frozen.functions, frozen.functions[0].address,
                    image_base=image_base)
    dependencies = external_dependencies(frozen.translated_bpf)
    body = bytearray(segment["bytes"])
    relocated = None
    # From version 3 on the export always carries a table, and an empty one is
    # a real answer: this program resolved nothing from its kernel.
    if getattr(frozen, "version", 2) >= 3 or getattr(frozen, "relocations", ()):
        if image_base is None:
            fail("relocating a placement needs the address it is placed at")
        relocated = apply_relocations(
            body, frozen, compiler_origin=segment["compiler_origin"],
            image_base=image_base, bindings=bindings, symbols=symbols)
    exceptions = exception_table(
        frozen, compiler_origin=segment["compiler_origin"],
        image_base=image_base) if image_base is not None else []
    unsupported = unsupported_classes(frozen.translated_bpf)
    blocked: list[str] = list(unsupported)
    if getattr(frozen, "version", 2) < 4:
        blocked.append("the export predates the fault fixup table")
    if relocated is None:
        blocked.append("the export carries no relocation table")
    elif not relocated["resolved"]:
        blocked.append("%d recorded operands are unbound"
                       % len(relocated["unresolved"]))
    if exceptions and not fault_table_sink:
        blocked.append("%d fault fixups have nowhere to be installed"
                       % len(exceptions))
    record = {key: value for key, value in segment.items() if key != "bytes"}
    record.update({
        "artifact_sha256": frozen.sha256,
        "request_sha256": frozen.request_sha256,
        "program_id": frozen.program_id,
        "translated_bytes": len(frozen.translated_bpf),
        "dependencies": dependencies,
        "relocation_table": relocated,
        "exception_table": exceptions,
        "unsupported_classes": unsupported,
        # Every dependency class the program actually uses has to be accounted
        # for. Resolving the recorded operands is necessary and not sufficient:
        # an export that cannot state its fault fixups, a program whose fixups
        # have nowhere to be installed, and a class nothing records all keep the
        # placement out of reach.
        "entry_blocked_by": blocked,
        "entry_capable": not blocked,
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
