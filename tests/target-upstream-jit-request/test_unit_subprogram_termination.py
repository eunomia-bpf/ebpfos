#!/usr/bin/env python3
"""Every subprogram of a verifier unit must end the way check_subprogs demands.

`bpf_check()` runs `check_subprogs()` before it explores a single state, and
rejects the whole load with `last insn is not an exit or jmp` when any
subprogram's final instruction is not an exit, an unconditional jump, or a
no-return kfunc call (kernel/kernel/bpf/verifier.c:3753-3762).  The load then
reports `processed 0 insns`, so nothing downstream -- instruction budget, call
depth, bounded loops -- is measured at all.

Finding that costs a full compiler-guest KVM boot.  The same answer is a
structural property of the packed unit, so it is derived here instead.

Run with no arguments to self-test the rule.  Pass one or more built unit
directories to check them:

    test_unit_subprogram_termination.py .build/tujr-<name>
"""

from __future__ import annotations

import json
import pathlib
import sys

# kernel/arch: the three terminating opcodes check_subprogs() accepts.
BPF_JMP_EXIT = 0x95
BPF_JMP_JA = 0x05
BPF_JMP32_JA = 0x06
TERMINATING = (BPF_JMP_EXIT, BPF_JMP_JA, BPF_JMP32_JA)
BPF_JMP_CALL = 0x85
BPF_PSEUDO_CALL = 1


def subprogram_bounds(entries: list[int], instruction_count: int) \
        -> list[tuple[int, int]]:
    """Half-open [start, end) per subprogram, in instruction units."""
    ordered = sorted(set(entries))
    if not ordered:
        raise SystemExit("verifier unit declares no subprogram entry")
    if ordered[0] < 0 or ordered[-1] >= instruction_count:
        raise SystemExit("verifier unit subprogram entry is out of range")
    return list(zip(ordered, ordered[1:] + [instruction_count]))


def unterminated_subprograms(program: bytes, entries: list[int]) -> list[dict]:
    """Every subprogram check_subprogs() would reject, with why."""
    if len(program) % 8:
        raise SystemExit("verifier unit program is not whole instructions")
    count = len(program) // 8
    findings = []
    for index, (start, end) in enumerate(
            subprogram_bounds(entries, count)):
        opcode = program[(end - 1) * 8]
        if opcode in TERMINATING:
            continue
        findings.append({
            "subprogram": index,
            "start_instruction": start,
            "end_instruction": end,
            "instructions": end - start,
            "last_instruction": end - 1,
            "last_opcode": opcode,
            "last_raw": program[(end - 1) * 8:end * 8].hex(),
            # A call can still be legal, but only when the callee is a
            # no-return kfunc; that is the one case this cannot decide from
            # the packed bytes alone, so it is reported rather than judged.
            "undecidable_noreturn_call": opcode == BPF_JMP_CALL,
        })
    return findings


def unresolved_kfunc_sites(program: bytes) -> set[int]:
    """Sites the compiler guest rewrites before the kernel ever sees them.

    An upstream kfunc relocation is left encoded as `(call, pseudo, 0, -1)` --
    a call to its own address -- and the guest rewrites it to
    `BPF_PSEUDO_KFUNC_CALL` before `bpf_prog_load`
    (cmd/ebpfos-upstream-jit-compiler.c:726-739).  Counting one as a call
    target describes a program nobody loads, which is how six subprograms once
    got counted where the kernel sees one.
    """
    sites = set()
    for instruction in range(len(program) // 8):
        if (program[instruction * 8] == BPF_JMP_CALL and
                program[instruction * 8 + 1] >> 4 == BPF_PSEUDO_CALL and
                program[instruction * 8 + 2:instruction * 8 + 4] == b"\0\0" and
                int.from_bytes(program[instruction * 8 + 4:instruction * 8 + 8],
                               "little", signed=True) == -1):
            sites.add(instruction)
    return sites


def kernel_partition(program: bytes, kfunc_sites=()) -> list[int]:
    """The subprogram entries the kernel derives, by its own rule.

    `bpf_check()` enumerates them from every `BPF_PSEUDO_CALL` target plus
    instruction 0.  The unit's own `component_layout` is a different partition
    and checking against it answers a different question.
    """
    excluded = set(kfunc_sites)
    entries = {0}
    for instruction in range(len(program) // 8):
        opcode = program[instruction * 8]
        source_register = program[instruction * 8 + 1] >> 4
        if (opcode == BPF_JMP_CALL and source_register == BPF_PSEUDO_CALL and
                instruction not in excluded):
            entries.add(instruction + 1 + int.from_bytes(
                program[instruction * 8 + 4:instruction * 8 + 8],
                "little", signed=True))
    return sorted(entries)


def check_unit(directory: pathlib.Path) -> list[dict]:
    program = (directory / "component-verifier-unit.bpf.bin").read_bytes()
    manifest = json.loads(
        (directory / "component-verifier-unit.manifest.json").read_bytes())
    if manifest["instructions"] != len(program) // 8:
        raise SystemExit("verifier unit manifest disagrees with its program")
    return unterminated_subprograms(
        program, kernel_partition(program, unresolved_kfunc_sites(program)))


def encode(opcode: int, dst: int = 0, src: int = 0,
           off: int = 0, imm: int = 0) -> bytes:
    return bytes([opcode, (src << 4) | dst]) + \
        off.to_bytes(2, "little", signed=True) + \
        imm.to_bytes(4, "little", signed=True)


MOV64_REG = encode(0xBF, dst=1, src=1)
EXIT = encode(BPF_JMP_EXIT)
JA = encode(BPF_JMP_JA, off=-1)
JA32 = encode(BPF_JMP32_JA, imm=-1)
CALL = encode(BPF_JMP_CALL, imm=17)


def self_test() -> None:
    # Each of the three accepted terminators ends a subprogram cleanly.
    for terminator in (EXIT, JA, JA32):
        program = MOV64_REG + terminator + MOV64_REG + EXIT
        assert unterminated_subprograms(program, [0, 2]) == [], terminator.hex()

    # The exact defect the BusyBox unit carries: a subprogram that is one
    # register move, with the next entry immediately after it.
    program = MOV64_REG + MOV64_REG + EXIT
    found = unterminated_subprograms(program, [0, 1])
    assert len(found) == 1, found
    assert found[0]["subprogram"] == 0
    assert found[0]["instructions"] == 1
    assert found[0]["last_opcode"] == 0xBF
    assert found[0]["last_raw"] == MOV64_REG.hex()
    assert found[0]["undecidable_noreturn_call"] is False

    # A trailing subprogram is bounded by the end of the program, not by a
    # following entry, so an unterminated last one is caught too.
    found = unterminated_subprograms(MOV64_REG + EXIT + MOV64_REG, [0, 2])
    assert [value["subprogram"] for value in found] == [1], found

    # A call is the one ending this cannot decide from bytes alone.
    found = unterminated_subprograms(MOV64_REG + CALL + MOV64_REG + EXIT,
                                     [0, 2])
    assert len(found) == 1 and found[0]["undecidable_noreturn_call"] is True

    # Duplicate and unordered entries describe the same partition.
    assert unterminated_subprograms(MOV64_REG + EXIT + MOV64_REG + EXIT,
                                    [2, 0, 0]) == []

    # A partition that leaves the program is a malformed unit, not a pass.
    for entries in ([0, 4], [-1, 0]):
        try:
            unterminated_subprograms(MOV64_REG + EXIT, entries)
        except SystemExit:
            continue
        raise AssertionError(f"accepted an out-of-range partition {entries}")
    try:
        unterminated_subprograms(MOV64_REG + b"\0", [0])
    except SystemExit:
        pass
    else:
        raise AssertionError("accepted a partial instruction")


def partition_self_test() -> None:
    """The partition follows calls, not the unit's own component records."""
    call_forward = encode(BPF_JMP_CALL, src=BPF_PSEUDO_CALL, imm=1)
    assert kernel_partition(call_forward + EXIT + MOV64_REG + EXIT) == [0, 2]
    # A self-referential encoding is an unresolved kfunc relocation, not a
    # call: the guest rewrites it, so it is no boundary and orphans nothing.
    self_call = encode(BPF_JMP_CALL, src=BPF_PSEUDO_CALL, imm=-1)
    program = MOV64_REG + self_call + EXIT
    assert unresolved_kfunc_sites(program) == {1}
    assert kernel_partition(program) == [0, 1], "raw partition"
    assert kernel_partition(program, unresolved_kfunc_sites(program)) == [0]
    assert unterminated_subprograms(
        program, kernel_partition(program,
                                  unresolved_kfunc_sites(program))) == []
    # A kfunc call is not a pseudo call and starts nothing.
    kfunc = encode(BPF_JMP_CALL, src=2, imm=99)
    assert kernel_partition(kfunc + EXIT) == [0]


def main(argv: list[str]) -> int:
    self_test()
    partition_self_test()
    status = 0
    for name in argv:
        directory = pathlib.Path(name)
        findings = check_unit(directory)
        if findings:
            status = 1
            print(f"EBPFOS_UNIT_SUBPROGRAM_TERMINATION_FAIL unit={directory} "
                  f"unterminated={len(findings)}")
            for value in findings[:16]:
                print("  subprogram %d [%d,%d) %d insn last=0x%02x raw=%s"
                      % (value["subprogram"], value["start_instruction"],
                         value["end_instruction"], value["instructions"],
                         value["last_opcode"], value["last_raw"]))
        else:
            print("EBPFOS_UNIT_SUBPROGRAM_TERMINATION_PASS "
                  f"unit={directory}")
    if not argv:
        print("EBPFOS_UNIT_SUBPROGRAM_TERMINATION_SELF_TEST_PASS "
              "rule=verifier.c:3753-3762 native_fallback=0")
    return status


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
