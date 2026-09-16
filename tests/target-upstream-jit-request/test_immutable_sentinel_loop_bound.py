import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/component-gen"))
import target_upstream_jit_request as request


def insn(code, destination=0, source=0, offset=0, immediate=0):
    return struct.pack(
        "<BBhi", code, destination | source << 4, offset, immediate)


def canonical_body(call_displacement=92):
    """The 16-insn immutable-sentinel walk exactly as the packer emits it."""
    return b"".join((
        insn(request.BPF_MOV32_REG, 6, 3),
        insn(request.BPF_MOV64_REG, 8, 2),
        insn(request.BPF_MOV64_REG, 7, 1),
        insn(request.BPF_LDX_DW, 2, 7),
        insn(request.BPF_JEQ_IMM, 2, offset=9),
        insn(request.BPF_MOV64_REG, 1, 8),
        insn(request.BPF_CALL, 0, request.BPF_PSEUDO_CALL, 0,
             call_displacement),
        insn(request.BPF_JMP32_JEQ, 0, offset=4),
        insn(request.BPF_LDX_DW, 2, 7, 16),
        insn(request.BPF_ADD64_IMM, 7, immediate=16),
        insn(request.BPF_JEQ_IMM, 2, offset=3),
        insn(request.BPF_JA, offset=-7),
        insn(request.BPF_JEQ_IMM, 7, offset=1),
        insn(request.BPF_LDX_W, 6, 7, 8),
        insn(request.BPF_MOV32_REG, 0, 6),
        insn(request.BPF_EXIT),
    ))


def tuples(body):
    return [struct.unpack_from("<BBhi", body, index * 8)
            for index in range(len(body) // 8)]


def reachable_slots(body):
    """Indices reachable from entry, following every static successor.

    A specialized slot the verifier never prints is invisible in a log-level
    comparison, so the CFG -- not the byte diff -- is what proves each rewrite
    is live.
    """
    instructions = tuples(body)
    jump_ops = (request.BPF_JA, request.BPF_JEQ_IMM, request.BPF_JMP32_JEQ,
                request.BPF_JNE_IMM)
    seen, pending = set(), [0]
    while pending:
        index = pending.pop()
        if index in seen or not 0 <= index < len(instructions):
            continue
        seen.add(index)
        opcode, _, offset, _ = instructions[index]
        if opcode == request.BPF_EXIT:
            continue
        if opcode in jump_ops:
            pending.append(index + 1 + offset)
            if opcode != request.BPF_JA:
                pending.append(index + 1)
        else:
            pending.append(index + 1)
    return seen


def simulate(body, arena, table_base, needle):
    """Run ``body`` against a full map value, returning (result, read offsets).

    ``arena`` is the whole 4096-byte slot-2 map value and ``table_base`` the
    arena offset the resource is mapped at, so a read at or past the arena end
    fails here exactly as the verifier rejects it.  ``needle`` is the key the
    name comparison matches.
    """
    instructions = tuples(body)
    # r1 arrives as the slot-2 map value base of the immutable table.
    registers, reads = {1: table_base}, []
    index = 0
    while True:
        opcode, regs, offset, immediate = instructions[index]
        src, dst = regs >> 4, regs & 15
        if opcode == request.BPF_MOV32_REG:
            registers[dst] = registers.get(src, 0) & 0xffffffff
        elif opcode == request.BPF_MOV64_REG:
            registers[dst] = registers.get(src, 0)
        elif opcode == request.BPF_MOV64_IMM:
            registers[dst] = immediate
        elif opcode == request.BPF_ADD64_IMM:
            registers[dst] = (registers.get(dst, 0) + immediate) & ((1 << 64) - 1)
        elif opcode in (request.BPF_LDX_DW, request.BPF_LDX_W):
            address = registers[src] + offset
            width = 8 if opcode == request.BPF_LDX_DW else 4
            reads.append(address)
            if address < 0 or address + width > len(arena):
                raise AssertionError(
                    f"read outside the map value at arena offset {address}")
            registers[dst] = int.from_bytes(
                arena[address:address + width], "little")
        elif opcode == request.BPF_CALL:
            # The packed name comparison matches the loaded key word; a match
            # returns 0, which [7] tests for zero to enter the value-load path.
            registers[0] = 0 if registers.get(2) == needle else 1
        elif opcode in (request.BPF_JEQ_IMM, request.BPF_JMP32_JEQ,
                        request.BPF_JNE_IMM):
            value = registers.get(dst, 0)
            if opcode == request.BPF_JMP32_JEQ:
                value &= 0xffffffff
            taken = (value == immediate if opcode != request.BPF_JNE_IMM
                     else value != immediate)
            index = index + 1 + offset if taken else index + 1
            continue
        elif opcode == request.BPF_JA:
            index = index + 1 + offset
            continue
        elif opcode == request.BPF_EXIT:
            return registers.get(0, 0), reads
        else:
            raise AssertionError(f"unhandled opcode 0x{opcode:02x}")
        index += 1


class ImmutableSentinelLoopBoundTest(unittest.TestCase):
    def test_canonical_body_is_recognized_and_rewritten(self):
        body = canonical_body()
        self.assertIsNone(request.immutable_sentinel_loop_bound(body * 2, 6))
        self.assertIsNone(request.immutable_sentinel_loop_bound(body[:120], 6))
        self.assertIsNone(request.immutable_sentinel_loop_bound(body, 1))
        rewritten = request.immutable_sentinel_loop_bound(body, 6)
        self.assertIsNotNone(rewritten)
        specialized, slots = rewritten
        self.assertEqual(len(specialized), len(body))
        self.assertEqual(slots, request.SENTINEL_LOOP_SPECIALIZED_SLOTS)
        before, after = tuples(body), tuples(specialized)
        self.assertEqual(
            [index for index in range(len(before)) if before[index] != after[index]],
            list(slots))
        self.assertEqual(after[4], (request.BPF_MOV64_IMM, 9, 0, 5))
        self.assertEqual(after[7], (request.BPF_JMP32_JEQ, 0, 5, 0))
        self.assertEqual(after[10], (request.BPF_ADD64_IMM, 9, 0, -1))
        self.assertEqual(after[11], (request.BPF_JNE_IMM, 9, -7, 0))
        self.assertEqual(after[12], (request.BPF_JA, 0, 1, 0))

    def test_every_slot_stays_reachable(self):
        specialized, _ = request.immutable_sentinel_loop_bound(canonical_body(), 6)
        self.assertEqual(reachable_slots(canonical_body()),
                         reachable_slots(specialized))
        self.assertEqual(reachable_slots(specialized),
                         set(range(request.SENTINEL_LOOP_BODY_INSN)))

    def arena_with(self, keys, base=4000):
        """A 4096-byte slot-2 map value with ``keys`` mapped at ``base``."""
        arena = bytearray(4096)
        for index, key in enumerate(keys):
            start = base + index * 16
            arena[start:start + 16] = key
        return bytes(arena), base

    def keys(self):
        """Five key/value records plus the all-zero terminator record."""
        return [bytes.fromhex(prefix + "ffffffff")
                + (index + 1).to_bytes(8, "little")
                for index, prefix in enumerate(
                    ("dba95790", "e3a95790", "eca95790", "f1a95790",
                     "f4a95790"))] + [bytes(16)]

    def test_walk_reads_every_record_and_never_the_terminator(self):
        arena, base = self.arena_with(self.keys())
        specialized, _ = request.immutable_sentinel_loop_bound(canonical_body(), 6)
        needle = int.from_bytes(bytes.fromhex("eca95790ffffffff"), "little")
        result, reads = simulate(specialized, arena, base, needle)
        self.assertEqual(result, 3)
        self.assertEqual(
            reads, [base, base + 16, base + 32, base + 40])
        self.assertNotIn(4096, reads)
        self.assertTrue(all(read < 4096 for read in reads))

    def test_exhausted_walk_returns_the_miss_value(self):
        arena, base = self.arena_with(self.keys())
        specialized, _ = request.immutable_sentinel_loop_bound(canonical_body(), 6)
        result, reads = simulate(specialized, arena, base, 0xdeadbeef)
        self.assertEqual(result, 0)
        self.assertEqual(reads, [base + index * 16 for index in range(6)])
        self.assertNotIn(4096, reads)



    def test_countdown_tracks_the_table_extent(self):
        body = canonical_body()
        for max_entries in (2, 6, 128):
            with self.subTest(max_entries=max_entries):
                specialized, _ = request.immutable_sentinel_loop_bound(
                    body, max_entries)
                self.assertEqual(tuples(specialized)[4][3], max_entries - 1)
        with self.assertRaisesRegex(request.RequestError, "does not fit"):
            request.immutable_sentinel_loop_bound(body, 0x80000002)


if __name__ == "__main__":
    unittest.main()
