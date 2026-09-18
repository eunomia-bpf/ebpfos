"""Pin when a second arena cast is redundant and when it is not.

`arena_pointer_load_casts` reports one cast site per dereference because it
runs on a program that has no casts yet. `dedupe_arena_pointer_casts` drops a
later cast only where the earlier one provably still holds. Every test below
is a reason it cannot hold; a wrong answer here removes a cast the emitted
program needs, and the verifier then rejects the base as a bare scalar.
"""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_upstream_jit_request as request  # noqa: E402

MOV64_REG, MOV64_IMM, LDDW, EXIT = 0xbf, 0xb7, 0x18, 0x95
LDX_DW, STX_B, ADD64_IMM, JA, JEQ_IMM = 0x79, 0x73, 0x07, 0x05, 0x15
CALL = 0x85


def instruction(opcode, destination=0, source=0, offset=0, immediate=0):
    return struct.pack('<BBhi', opcode,
                       (destination & 15) | ((source & 15) << 4),
                       offset, immediate)


class ArenaCastDedupeTests(unittest.TestCase):
    def dedupe(self, body, casts):
        return request.dedupe_arena_pointer_casts(bytearray(body), casts)

    def straight_line(self, *middle):
        """Two stores through r0 with `middle` between them."""
        return b''.join((
            instruction(LDX_DW, 0, 1),            # 0 r0 = *(u64 *)(r1)
            instruction(STX_B, 0, 2, offset=1),   # 1 store through r0
        ) + middle + (
            instruction(STX_B, 0, 2, offset=2),   # store through r0
            instruction(EXIT),
        ))

    def test_a_second_use_in_the_same_run_is_redundant(self):
        body = self.straight_line()
        self.assertEqual(self.dedupe(body, [(1, 0), (2, 0)]), [(1, 0)])

    def test_a_branch_target_in_between_keeps_the_second(self):
        # 2: goto +0 -- its target is 3, so 3 is reachable another way.
        body = self.straight_line(instruction(JA, offset=0))
        self.assertEqual(self.dedupe(body, [(1, 0), (3, 0)]),
                         [(1, 0), (3, 0)])

    def test_a_write_to_the_register_keeps_the_second(self):
        body = self.straight_line(instruction(ADD64_IMM, 0, immediate=32))
        self.assertEqual(self.dedupe(body, [(1, 0), (3, 0)]),
                         [(1, 0), (3, 0)])

    def test_a_reload_of_the_base_keeps_the_second(self):
        body = self.straight_line(instruction(LDX_DW, 0, 0))
        self.assertEqual(self.dedupe(body, [(1, 0), (3, 0)]),
                         [(1, 0), (3, 0)])

    def test_a_call_keeps_a_second_cast_of_an_argument_register(self):
        body = b''.join([
            instruction(LDX_DW, 1, 1),
            instruction(STX_B, 1, 2, offset=1),
            instruction(CALL, source=request.BPF_PSEUDO_CALL, immediate=2),
            instruction(STX_B, 1, 2, offset=2),
            instruction(EXIT),
            instruction(MOV64_IMM, 0),
            instruction(EXIT),
        ])
        self.assertEqual(self.dedupe(body, [(1, 1), (3, 1)]),
                         [(1, 1), (3, 1)])

    def test_a_call_does_not_clobber_a_callee_saved_register(self):
        """BPF preserves r6-r9 across a call, so the cast still holds."""
        body = b''.join([
            instruction(LDX_DW, 6, 1),
            instruction(STX_B, 6, 2, offset=1),
            instruction(CALL, source=request.BPF_PSEUDO_CALL, immediate=2),
            instruction(STX_B, 6, 2, offset=2),
            instruction(EXIT),
            instruction(MOV64_IMM, 0),
            instruction(EXIT),
        ])
        self.assertEqual(self.dedupe(body, [(1, 6), (3, 6)]), [(1, 6)])

    def test_registers_are_independent(self):
        body = b''.join([
            instruction(LDX_DW, 0, 1),
            instruction(LDX_DW, 3, 1),
            instruction(STX_B, 0, 2),
            instruction(STX_B, 3, 2),
            instruction(STX_B, 0, 2, offset=1),
            instruction(STX_B, 3, 2, offset=1),
            instruction(EXIT),
        ])
        self.assertEqual(self.dedupe(body, [(2, 0), (3, 3), (4, 0), (5, 3)]),
                         [(2, 0), (3, 3)])

    def test_a_conditional_jump_over_the_second_use_keeps_it(self):
        body = b''.join([
            instruction(LDX_DW, 0, 1),
            instruction(STX_B, 0, 2),             # 1
            instruction(JEQ_IMM, 9, offset=1),    # 2 -> 4
            instruction(MOV64_IMM, 8),            # 3
            instruction(STX_B, 0, 2, offset=1),   # 4 also reached from 2
            instruction(EXIT),
        ])
        self.assertEqual(self.dedupe(body, [(1, 0), (4, 0)]),
                         [(1, 0), (4, 0)])

    def test_output_stays_sorted_and_is_a_subset(self):
        body = self.straight_line()
        casts = [(2, 0), (1, 0)]
        kept = self.dedupe(body, casts)
        self.assertEqual(kept, sorted(kept))
        self.assertTrue(set(kept) <= set(casts))

    def test_no_casts_is_no_casts(self):
        self.assertEqual(self.dedupe(self.straight_line(), []), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
