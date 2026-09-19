"""Classify what a canonical-BPF loop body dereferences.

The upstream verifier rejects an ordinary backedge with "infinite loop
detected" even when its state is already contained in a visited one. Accepting
such a backedge establishes partial correctness -- every state the loop can
reach has been checked -- and leaves termination as a separate obligation. That
is only a safe trade where the *executed* accesses in the body are safe, so the
question this answers is: what does each loop body dereference?

Three answers matter:

* ``arena`` -- the base is ``PTR_TO_ARENA``. ``check_mem_access`` applies no
  bound to it (``kernel/kernel/bpf/verifier.c``) and the x86 JIT confines the
  address to the arena region by construction, so no iteration of the loop can
  leave it. Containment acceptance adds no reachable access.
* ``stack`` -- the base is the frame pointer. The verifier bounds every such
  access against the frame on the path it checks, and the frame does not move.
* ``map_value`` / ``unknown`` -- the base is a pointer the verifier *does*
  bound, or one this analysis cannot name. A later iteration can present a
  different offset, so containment pruning is only sound once precision
  propagation closes it. These are the loops a verifier change must not accept
  blindly.

This is a screening over real bytes, not a proof: ``unknown`` means the
analysis could not name the base, never that the access is unsafe.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence
import collections
import struct

ARENA = "arena"
STACK = "stack"
MAP_VALUE = "map_value"
UNKNOWN = "unknown"

BPF_LDDW = 0x18
BPF_CALL = 0x85
BPF_EXIT = 0x95
BPF_JA = 0x05
BPF_JA32 = 0x06
BPF_MOV64_REG = 0xBF
BPF_ADDR_SPACE_CAST = 1
BPF_REG_FP = 10
BPF_PSEUDO_MAP_FD = 1
BPF_PSEUDO_MAP_VALUE = 2


def _decode(program: bytes, index: int) -> tuple[int, int, int, int]:
    return struct.unpack_from("<BBhi", program, index * 8)


def instruction_starts(program: bytes, entry: int, count: int) -> list[int]:
    """Indices that begin an instruction, skipping ldimm64 second words."""
    starts: list[int] = []
    index = entry
    while index < entry + count:
        starts.append(index)
        index += 2 if program[index * 8] == BPF_LDDW else 1
    return starts


def _successors(program: bytes, index: int) -> list[int]:
    opcode, _registers, offset, immediate = _decode(program, index)
    if opcode == BPF_LDDW:
        return [index + 2]
    if opcode == BPF_EXIT:
        return []
    if opcode == BPF_JA:
        return [index + 1 + offset]
    if opcode == BPF_JA32:
        return [index + 1 + immediate]
    if opcode & 0x07 in (5, 6) and opcode not in (BPF_CALL, 0x8D):
        return [index + 1 + offset, index + 1]
    return [index + 1]


def _transfer(program: bytes, index: int,
              kinds: Mapping[int, str]) -> dict[int, str]:
    opcode, registers, offset, immediate = _decode(program, index)
    destination, source = registers & 15, registers >> 4
    instruction_class = opcode & 0x07
    updated = dict(kinds)
    if instruction_class == 1:                      # LDX writes its result
        updated.pop(destination, None)
    elif opcode == BPF_LDDW:
        updated[destination] = (
            MAP_VALUE if source in (BPF_PSEUDO_MAP_FD, BPF_PSEUDO_MAP_VALUE)
            else UNKNOWN)
    elif opcode in (BPF_CALL, 0x8D):
        for register in range(6):
            updated.pop(register, None)
    elif instruction_class in (4, 7):
        if opcode == BPF_MOV64_REG and offset == BPF_ADDR_SPACE_CAST \
                and immediate:
            updated[destination] = ARENA
        elif opcode == BPF_MOV64_REG:
            if source in kinds:
                updated[destination] = kinds[source]
            else:
                updated.pop(destination, None)
        elif kinds.get(destination) == ARENA:
            pass                                    # arena arithmetic stays arena
        elif kinds.get(destination) == STACK and not opcode & 0x08:
            pass                                    # fp + constant stays stack
        else:
            updated.pop(destination, None)
    return updated


def component_base_kinds(program: bytes, entry: int,
                         count: int) -> dict[int, dict[int, str]]:
    """Register base kinds before each instruction, to a fixpoint.

    Merging is disagreement-to-absent: a register named differently on two
    reaching paths is simply not named, which reports ``unknown`` rather than
    guessing. That keeps the screening conservative in the direction that
    matters.
    """
    before: dict[int, dict[int, str]] = {}
    pending = [(entry, {BPF_REG_FP: STACK})]
    while pending:
        index, kinds = pending.pop()
        if not entry <= index < entry + count:
            continue
        seen = before.get(index)
        if seen is None:
            merged = dict(kinds)
        else:
            merged = {register: value for register, value in seen.items()
                      if kinds.get(register) == value}
            if merged == seen:
                continue
        before[index] = merged
        for successor in _successors(program, index):
            pending.append((successor, _transfer(program, index, merged)))
    return before


def backedges(program: bytes, entry: int, count: int) -> list[tuple[int, int]]:
    """(branch, target) pairs whose target is at or before the branch."""
    starts = set(instruction_starts(program, entry, count))
    found: list[tuple[int, int]] = []
    for index in sorted(starts):
        opcode, _registers, offset, _immediate = _decode(program, index)
        if opcode & 0x07 not in (5, 6) or opcode in (BPF_CALL, 0x8D, BPF_EXIT):
            continue
        if opcode in (BPF_JA32,):
            continue
        target = index + 1 + offset
        if target <= index and target in starts:
            found.append((index, target))
    return found


def loop_body_bases(program: bytes, entry: int, count: int,
                    branch: int, target: int,
                    kinds: Mapping[int, Mapping[int, str]] | None = None
                    ) -> collections.Counter:
    """How many dereferences in [target, branch] use each base kind."""
    if kinds is None:
        kinds = component_base_kinds(program, entry, count)
    uses: collections.Counter = collections.Counter()
    index = target
    while index <= branch and index < entry + count:
        opcode, registers, _offset, _immediate = _decode(program, index)
        destination, source = registers & 15, registers >> 4
        instruction_class = opcode & 0x07
        named = kinds.get(index, {})
        if instruction_class == 1:
            uses[named.get(source, UNKNOWN)] += 1
        elif instruction_class in (2, 3):
            uses[named.get(destination, UNKNOWN)] += 1
        index += 2 if opcode == BPF_LDDW else 1
    return uses


def containment_safe(uses: Mapping[str, int]) -> bool:
    """Is every dereference through a base no iteration can move out of?"""
    return not uses.get(MAP_VALUE) and not uses.get(UNKNOWN)


def classify_program(program: bytes,
                     layout: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Screen every backedge of every packed component."""
    ordered = sorted(layout, key=lambda value: value["entry_instruction"])
    summary: collections.Counter = collections.Counter()
    unsafe: list[dict[str, Any]] = []
    for component in ordered:
        entry = component["entry_instruction"]
        count = component["packed_instructions"]
        edges = backedges(program, entry, count)
        if not edges:
            continue
        kinds = component_base_kinds(program, entry, count)
        for branch, target in edges:
            uses = loop_body_bases(program, entry, count, branch, target,
                                   kinds)
            if not uses:
                summary["no dereference"] += 1
            elif containment_safe(uses):
                summary["containment-safe"] += 1
            else:
                summary["needs precision"] += 1
                unsafe.append({"target": target, "branch": branch,
                               "bases": dict(uses)})
    return {"summary": dict(summary), "needs_precision": unsafe}
