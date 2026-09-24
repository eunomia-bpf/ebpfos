#!/usr/bin/env python3
"""A fall-through across a unit subprogram boundary is made explicit.

`check_subprogs()` will not let one subprogram flow into another, and the
kernel derives the boundaries itself from every `BPF_PSEUDO_CALL` target --
with no exclusion list, so a relocation the generator still considers
unresolved is a call as far as the partition is concerned.  The compiler's own
fall-through has to survive that, which is what `goto +0` says.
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
JA0 = insn(REQUEST.BPF_JA)
CAST = insn(0xBF, dst=1, src=1, off=1, imm=1)


def call(target_offset: int) -> bytes:
    return insn(REQUEST.BPF_CALL, src=REQUEST.BPF_PSEUDO_CALL,
                imm=target_offset)


def kfunc_call() -> bytes:
    return insn(REQUEST.BPF_CALL, src=REQUEST.BPF_PSEUDO_KFUNC_CALL, imm=99)


def run(program: bytes, adapter: int = 0, layout=None, call_sites=None):
    restoration = list(range(len(program) // 8 - adapter))
    return REQUEST.terminate_fall_through_subprograms(
        bytearray(program), restoration, adapter,
        layout if layout is not None else [], call_sites or [])


def decode(program: bytes) -> list[tuple[int, int]]:
    return [(program[i * 8], struct.unpack_from("<i", program, i * 8 + 4)[0])
            for i in range(len(program) // 8)]


def main() -> int:
    # Nothing to do: every subprogram already terminates.
    program = call(1) + EXIT + MOV + EXIT
    out, restoration, layout, sites, added = run(program)
    assert added == 0 and bytes(out) == program, added
    assert restoration == list(range(4))

    # A component that is one address-space cast, falling into a body some
    # other instruction calls.  The cast keeps its meaning and gains an end.
    program = call(1) + CAST + MOV + EXIT
    out, restoration, layout, sites, added = run(program)
    assert added == 1, added
    assert bytes(out) == call(2) + CAST + JA0 + MOV + EXIT, bytes(out).hex()
    # The inserted jump carries the source index of the extent it terminates,
    # so the map stays exactly as long as the program.
    assert restoration == [0, 1, 1, 2, 3], restoration
    assert len(restoration) == len(out) // 8

    # The self-referential placeholder a deferred relocation leaves behind is,
    # to the kernel, a call to its own address -- so it starts a subprogram and
    # orphans whatever ran into it.  Same rule, no mention of the relocation.
    placeholder = insn(REQUEST.BPF_CALL, src=REQUEST.BPF_PSEUDO_CALL, imm=-1)
    program = MOV32 + placeholder + EXIT
    out, restoration, layout, sites, added = run(program)
    assert added == 1, added
    assert bytes(out) == MOV32 + JA0 + placeholder + EXIT, bytes(out).hex()
    # A self-call still names itself after the move.
    assert decode(bytes(out))[2] == (REQUEST.BPF_CALL, -1)

    # A kfunc call is the ending the bytes cannot decide, so it is left alone.
    program = call(1) + kfunc_call() + MOV + EXIT
    out, restoration, layout, sites, added = run(program)
    assert added == 0, "a kfunc call was treated as a fall-through"

    # Displacements are rebound over an insertion, forwards and backwards.
    # Two boundaries fall through here, so two jumps are added and every call
    # has to survive both.
    program = call(3) + MOV32 + EXIT + MOV + EXIT + call(-4) + EXIT
    out, restoration, layout, sites, added = run(program)
    assert added == 2, added
    decoded = decode(bytes(out))
    entries = REQUEST.kernel_subprogram_entries(bytes(out))
    assert decoded[0][0] == REQUEST.BPF_CALL
    assert 0 + 1 + decoded[0][1] in entries, "forward call lost its target"
    backward = next(i for i, (op, imm) in enumerate(decoded)
                    if op == REQUEST.BPF_CALL and imm < 0)
    assert backward + 1 + decoded[backward][1] in entries, \
        "backward call lost its target"

    # Every boundary the kernel derives now ends in a terminator.
    for source in (call(1) + CAST + MOV + EXIT,
                   MOV32 + placeholder + EXIT,
                   call(3) + MOV32 + EXIT + MOV + EXIT + call(-4) + EXIT):
        out, _, _, _, _ = run(source)
        entries = REQUEST.kernel_subprogram_entries(bytes(out))
        for end in entries[1:] + [len(out) // 8]:
            assert not REQUEST.subprogram_falls_through(bytes(out), end - 1), \
                f"boundary at {end} still falls through"

    # Layout extents and recorded call sites move with the bytes.
    program = call(1) + CAST + MOV + EXIT
    layout = [{"component_identity": "a", "unit_entry_instruction": 1,
               "packed_instructions": 1},
              {"component_identity": "b", "unit_entry_instruction": 2,
               "packed_instructions": 2}]
    out, restoration, moved_layout, sites, added = run(
        program, layout=layout, call_sites=[0])
    assert moved_layout[0]["unit_entry_instruction"] == 1
    assert moved_layout[0]["packed_instructions"] == 2, \
        "the extent must cover the jump that ends it"
    assert moved_layout[1]["unit_entry_instruction"] == 3
    assert moved_layout[1]["packed_instructions"] == 2
    assert sites == [0], sites
    # Nothing else about a record is disturbed.
    assert moved_layout[0]["component_identity"] == "a"

    # An adapter that could fall through is refused rather than jumped over:
    # the adapter has no source instruction to attribute a jump to.
    try:
        # Instruction 0 is the adapter and instruction 1 is called, so the
        # adapter itself would need the jump.
        run(MOV32 + MOV + call(-2) + EXIT, adapter=1)
    except REQUEST.RequestError:
        pass
    else:
        raise AssertionError("an adapter fall-through was silently patched")

    # A call that leaves the program is a malformed unit, not a partition.
    try:
        run(call(64) + EXIT)
    except REQUEST.RequestError:
        pass
    else:
        raise AssertionError("a call target outside the program was accepted")

    print("EBPFOS_UNIT_FALL_THROUGH_TERMINATOR_PASS "
          "rule=verifier.c:3753-3762 cases=9 native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
