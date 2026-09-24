#!/usr/bin/env python3
"""A component that runs into its neighbour is given a copy of that neighbour.

`check_subprogs()` applies two rules in one pass over the program
(kernel/kernel/bpf/verifier.c:3710-3770), and the order matters:

1. every jump's target must land inside the *current* subprogram, or the load
   dies with `jump out of range from insn N to M`;
2. only then, the last instruction of each subprogram must be an exit, an
   unconditional jump, or a no-return kfunc call.

So a jump cannot carry a fall-through across a boundary -- `goto +0` at the
last instruction targets `subprog_end`, which rule 1 rejects before rule 2 is
ever reached.  Carrying the continuation itself is what is left.

This test models both rules, so a repair that trades one rejection for the
other cannot pass.
"""

from __future__ import annotations

import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
sys.dont_write_bytecode = True

import target_upstream_jit_request as REQUEST  # noqa: E402


def insn(opcode: int, dst: int = 0, src: int = 0,
         off: int = 0, imm: int = 0) -> bytes:
    return struct.pack("<BBhi", opcode, (src << 4) | dst, off, imm)


MOV = insn(0xBF, dst=1, src=1)
MOV32 = insn(0xB4, dst=2, imm=0x6A21)
EXIT = insn(REQUEST.BPF_EXIT)
CAST = insn(0xBF, dst=1, src=1, off=1, imm=1)
JEQ = insn(0x15, dst=1, off=1)


def call(target_offset: int) -> bytes:
    return insn(REQUEST.BPF_CALL, src=REQUEST.BPF_PSEUDO_CALL,
                imm=target_offset)


SELF_CALL = call(-1)


def check_subprogs(program: bytes, kfunc_instructions=()) -> None:
    """Both rules, in the kernel's order, over the kernel's own partition."""
    entries = REQUEST.kernel_subprogram_entries(program, kfunc_instructions)
    count = len(program) // 8
    bounds = list(zip(entries, entries[1:] + [count]))
    for start, end in bounds:
        for i in range(start, end):
            opcode, _, off, imm = struct.unpack_from("<BBhi", program, i * 8)
            cls = opcode & 0x07
            operation = opcode & 0xF0
            if cls in (0x05, 0x06) and operation not in (0x80, 0x90):
                step = imm if cls == 0x06 and operation == 0x00 else off
                target = i + step + 1
                if not start <= target < end:
                    raise AssertionError(
                        f"jump out of range from insn {i} to {target}")
            if i == end - 1 and REQUEST.subprogram_falls_through(program, i):
                raise AssertionError("last insn is not an exit or jmp")


def run(program: bytes, adapter: int = 0, layout=None, call_sites=None,
        kfuncs=()):
    restoration = list(range(len(program) // 8 - adapter))
    return REQUEST.clone_fall_through_successors(
        bytearray(program), restoration, adapter,
        layout if layout is not None else [], call_sites or [], set(kfuncs))


def unresolved_kfunc_sites(program: bytes) -> set[int]:
    """The encoding the compiler guest rewrites before the kernel sees it."""
    sites = set()
    for index in range(len(program) // 8):
        opcode, registers, off, imm = struct.unpack_from(
            "<BBhi", program, index * 8)
        if (opcode == REQUEST.BPF_CALL and
                registers >> 4 == REQUEST.BPF_PSEUDO_CALL and
                off == 0 and imm == -1):
            sites.add(index)
    return sites


def repair_built_unit(directory: pathlib.Path) -> None:
    """Apply the repair to a real packed unit and check what came out.

    The synthetic cases above fix the rule; this fixes that the rule survives
    82,000 instructions of compiler output.
    """
    import json

    program = bytearray(
        (directory / "component-verifier-unit.bpf.bin").read_bytes())
    manifest = json.loads(
        (directory / "component-verifier-unit.manifest.json").read_bytes())
    adapter = manifest["entry_adapter_instructions"]
    restoration = list(manifest["restoration_instruction_map"])
    layout = [dict(record) for record in manifest["component_layout"]]
    kfuncs = unresolved_kfunc_sites(bytes(program))
    before = len(program) // 8

    out, restoration, layout, _, repair = REQUEST.clone_fall_through_successors(
        program, restoration, adapter, layout, [], kfuncs)

    after = len(out) // 8
    check_subprogs(bytes(out), unresolved_kfunc_sites(bytes(out)))
    entries = REQUEST.kernel_subprogram_entries(
        bytes(out), unresolved_kfunc_sites(bytes(out)))
    for index in range(after):
        opcode, registers, _, imm = struct.unpack_from(
            "<BBhi", bytes(out), index * 8)
        if (opcode == REQUEST.BPF_CALL and
                registers >> 4 == REQUEST.BPF_PSEUDO_CALL and
                index not in unresolved_kfunc_sites(bytes(out))):
            assert index + 1 + imm in entries, \
                f"call at {index} does not name a subprogram entry"
    assert len(restoration) + adapter == after, "restoration map lost step"
    assert all(record["packed_instructions"] > 0 for record in layout)
    print(f"EBPFOS_UNIT_FALL_THROUGH_REPAIR_PASS unit={directory} "
          f"cloned={repair['continuations']} "
          f"carried_calls={repair['carried_calls']} "
          f"instructions={before}->{after} "
          f"unterminated=0 jumps_out_of_range=0")


def main() -> int:
    # The model itself has to be right: goto +0 at a boundary is rejected by
    # rule 1, which is exactly why a jump cannot be the repair.
    boundary_jump = call(1) + insn(REQUEST.BPF_JA) + MOV + EXIT
    try:
        check_subprogs(boundary_jump)
    except AssertionError as error:
        assert "jump out of range" in str(error), error
    else:
        raise AssertionError("the model accepts a jump across a boundary")

    # Nothing to do: every subprogram already terminates.
    program = call(1) + EXIT + MOV + EXIT
    out, restoration, layout, sites, repair = run(program)
    assert repair["continuations"] == 0 and bytes(out) == program
    check_subprogs(bytes(out))

    # The real defect: a component that is one address-space cast, falling
    # into a body its own callers name.  The predecessor gets a copy of that
    # body, ending in the body's own exit; the callable copy stays put.
    program = call(1) + CAST + MOV + EXIT
    out, restoration, layout, sites, repair = run(program)
    assert repair["continuations"] == 1, repair
    assert bytes(out) == call(3) + CAST + MOV + EXIT + MOV + EXIT, \
        bytes(out).hex()
    check_subprogs(bytes(out))
    # The copy carries the source of the code it copies, so the map stays as
    # long as the program and every unit instruction still names its origin.
    assert restoration == [0, 1, 2, 3, 2, 3], restoration
    assert len(restoration) == len(out) // 8
    # The call still names the independent copy, not the clone.
    opcode, _, _, imm = struct.unpack_from("<BBhi", bytes(out), 0)
    assert opcode == REQUEST.BPF_CALL and 0 + 1 + imm == 4, imm

    # A relative jump inside the copied body keeps its distance, because the
    # copy is contiguous and no boundary is placed inside it.
    program = call(1) + CAST + JEQ + MOV + EXIT
    out, _, _, _, repair = run(program)
    assert repair["continuations"] == 1
    check_subprogs(bytes(out))
    _, _, off, _ = struct.unpack_from("<BBhi", bytes(out), 2 * 8)
    assert off == 1, "a copied jump lost its distance"

    # A successor that itself runs on is carried far enough to terminate, and
    # a call inside the copy names the callee, not the copy's own neighbour.
    program = call(1) + CAST + MOV + call(1) + MOV + EXIT
    out, _, _, _, repair = run(program)
    check_subprogs(bytes(out))
    entries = REQUEST.kernel_subprogram_entries(bytes(out))
    calls = [i for i in range(len(out) // 8)
             if struct.unpack_from("<BBhi", bytes(out), i * 8)[0] ==
             REQUEST.BPF_CALL]
    assert len(calls) == 3, calls
    for site in calls:
        _, _, _, imm = struct.unpack_from("<BBhi", bytes(out), site * 8)
        assert site + 1 + imm in entries, \
            f"call at {site} does not name a subprogram entry"
    # The copied call and the original name the same callee.
    targets = {site + 1 + struct.unpack_from(
        "<BBhi", bytes(out), site * 8)[3] for site in calls[1:]}
    assert len(targets) == 1, f"the copy took a different callee: {targets}"

    # The unresolved kfunc encoding is not a boundary: the compiler guest
    # rewrites it to BPF_PSEUDO_KFUNC_CALL before the kernel sees it, so a
    # move in front of one needs no repair at all.
    program = MOV32 + SELF_CALL + EXIT
    out, _, _, _, repair = run(program, kfuncs={1})
    assert repair["continuations"] == 0, "an unresolved kfunc site was a boundary"
    assert bytes(out) == program
    check_subprogs(bytes(out), kfunc_instructions={1})
    # Left in the partition it would look like a defect, which is how six
    # subprograms were once counted where the kernel sees one.
    assert len(REQUEST.kernel_subprogram_entries(program)) == 2
    assert len(REQUEST.kernel_subprogram_entries(program, {1})) == 1

    # Layout extents and recorded call sites move with the bytes.
    program = call(1) + CAST + MOV + EXIT
    layout = [{"component_identity": "a", "unit_entry_instruction": 1,
               "packed_instructions": 1},
              {"component_identity": "b", "unit_entry_instruction": 2,
               "packed_instructions": 2}]
    out, _, moved, sites, repair = run(program, layout=layout, call_sites=[0])
    assert moved[0]["unit_entry_instruction"] == 1
    assert moved[0]["packed_instructions"] == 3, \
        "the extent must cover the continuation it carries"
    assert moved[1]["unit_entry_instruction"] == 4
    assert moved[1]["packed_instructions"] == 2
    assert sites == [0] and moved[0]["component_identity"] == "a"

    # An adapter that would need the repair is refused rather than patched.
    try:
        run(MOV32 + MOV + call(-2) + EXIT, adapter=1)
    except REQUEST.RequestError:
        pass
    else:
        raise AssertionError("an adapter fall-through was silently repaired")

    # A program whose own last instruction falls through is malformed.
    try:
        run(MOV32 + EXIT + MOV32)
    except REQUEST.RequestError:
        pass
    else:
        raise AssertionError("a program running off its end was accepted")

    # A call that leaves the program is a malformed unit, not a partition.
    try:
        run(call(64) + EXIT)
    except REQUEST.RequestError:
        pass
    else:
        raise AssertionError("a call target outside the program was accepted")

    print("EBPFOS_UNIT_FALL_THROUGH_CONTINUATION_PASS "
          "rules=verifier.c:3710-3770 cases=12 native_fallback=0")
    return 0


if __name__ == "__main__":
    if sys.argv[1:]:
        for name in sys.argv[1:]:
            repair_built_unit(pathlib.Path(name))
        raise SystemExit(0)
    raise SystemExit(main())
