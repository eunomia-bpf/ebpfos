"""What a canonical-BPF loop body dereferences, and why it decides safety.

Accepting a containment-closed backedge instead of rejecting it as an infinite
loop establishes partial correctness: every state the loop reaches has been
checked. That is only a safe trade where the executed accesses in the body are
safe on every iteration. `arena` bases are, because the verifier applies no
bound to PTR_TO_ARENA and the JIT confines the address to the arena region;
`stack` bases are, because the frame does not move. A base the verifier does
bound is not, because a later iteration can present a different offset.

Each test is one way that distinction can be got wrong. `unknown` is the
conservative answer, never a claim that an access is unsafe.
"""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import canonical_loop_body_bases as bases  # noqa: E402

LDX_DW, STX_DW, LDDW, EXIT, JA = 0x79, 0x7b, 0x18, 0x95, 0x05
MOV64_REG, MOV64_IMM, ADD64_IMM, ADD64_REG = 0xbf, 0xb7, 0x07, 0x0f
JNE_REG, JEQ_IMM, CALL = 0x5d, 0x15, 0x85
CAST = bases.BPF_ADDR_SPACE_CAST


def insn(opcode, destination=0, source=0, offset=0, immediate=0):
    return struct.pack('<BBhi', opcode,
                       (destination & 15) | ((source & 15) << 4),
                       offset, immediate)


class LoopBodyBaseTests(unittest.TestCase):
    def classify(self, *body):
        program = b''.join(body)
        count = len(program) // 8
        edges = bases.backedges(program, 0, count)
        self.assertEqual(len(edges), 1, edges)
        branch, target = edges[0]
        uses = bases.loop_body_bases(program, 0, count, branch, target)
        return uses, bases.containment_safe(uses)

    def walk(self, *head, body=()):
        """A backedge at the end whose body is `body`."""
        return (*head, *body, insn(JNE_REG, 9, 8, offset=-(len(head) + len(body))),
                insn(EXIT))

    # --- the safe classes -------------------------------------------------

    def test_an_arena_base_is_containment_safe(self):
        uses, safe = self.classify(
            insn(MOV64_REG, 1, 1, offset=CAST, immediate=1),
            insn(LDX_DW, 7, 1, offset=-24),
            insn(LDX_DW, 9, 1),
            insn(JNE_REG, 9, 8, offset=-3),
            insn(EXIT))
        self.assertEqual(dict(uses), {bases.ARENA: 2})
        self.assertTrue(safe)

    def test_arena_arithmetic_stays_arena(self):
        uses, safe = self.classify(
            insn(MOV64_REG, 1, 1, offset=CAST, immediate=1),
            insn(ADD64_IMM, 1, immediate=32),
            insn(LDX_DW, 7, 1),
            insn(JNE_REG, 9, 8, offset=-3),
            insn(EXIT))
        self.assertTrue(safe)

    def test_a_frame_pointer_base_is_containment_safe(self):
        uses, safe = self.classify(
            insn(MOV64_REG, 4, 10),
            insn(ADD64_IMM, 4, immediate=-24),
            insn(STX_DW, 4, 2),
            insn(JNE_REG, 9, 8, offset=-3),
            insn(EXIT))
        self.assertEqual(dict(uses), {bases.STACK: 1})
        self.assertTrue(safe)

    def test_a_body_with_no_dereference_reports_none(self):
        uses, safe = self.classify(
            insn(ADD64_IMM, 1, immediate=1),
            insn(JNE_REG, 9, 8, offset=-2),
            insn(EXIT))
        self.assertEqual(dict(uses), {})
        self.assertTrue(safe)

    # --- the classes a verifier change must not accept blindly ------------

    def test_a_map_value_base_needs_precision(self):
        uses, safe = self.classify(
            insn(LDDW, 1, source=bases.BPF_PSEUDO_MAP_VALUE, immediate=1),
            insn(0),
            insn(LDX_DW, 7, 1),
            insn(JNE_REG, 9, 8, offset=-4),
            insn(EXIT))
        self.assertEqual(dict(uses), {bases.MAP_VALUE: 1})
        self.assertFalse(safe)

    def test_an_unnamed_base_needs_precision(self):
        uses, safe = self.classify(
            insn(LDX_DW, 1, 8),          # r1 from memory: not named
            insn(LDX_DW, 7, 1),          # and neither is this base
            insn(JNE_REG, 9, 8, offset=-3),
            insn(EXIT))
        self.assertEqual(dict(uses), {bases.UNKNOWN: 2})
        self.assertFalse(safe)

    def test_a_cast_to_the_other_address_space_is_not_arena(self):
        """Only imm != 0 with off == BPF_ADDR_SPACE_CAST yields PTR_TO_ARENA."""
        uses, safe = self.classify(
            insn(MOV64_REG, 1, 1, offset=CAST, immediate=0),
            insn(LDX_DW, 7, 1),
            insn(JNE_REG, 9, 8, offset=-3),
            insn(EXIT))
        self.assertFalse(safe)

    def test_a_call_unnames_the_argument_registers(self):
        uses, safe = self.classify(
            insn(MOV64_REG, 1, 1, offset=CAST, immediate=1),
            insn(CALL, immediate=5),
            insn(LDX_DW, 7, 1),
            insn(JNE_REG, 9, 8, offset=-4),
            insn(EXIT))
        self.assertEqual(dict(uses), {bases.UNKNOWN: 1})
        self.assertFalse(safe)

    def test_a_callee_saved_arena_base_survives_a_call(self):
        uses, safe = self.classify(
            insn(MOV64_REG, 6, 6, offset=CAST, immediate=1),
            insn(CALL, immediate=5),
            insn(LDX_DW, 7, 6),
            insn(JNE_REG, 9, 8, offset=-4),
            insn(EXIT))
        self.assertEqual(dict(uses), {bases.ARENA: 1})
        self.assertTrue(safe)

    # --- the merge is conservative ----------------------------------------

    def test_disagreeing_paths_leave_the_base_unnamed(self):
        program = b''.join([
            insn(JEQ_IMM, 3, offset=2),                       # 0 -> 3
            insn(MOV64_REG, 1, 1, offset=CAST, immediate=1),  # 1 arena
            insn(JA, offset=1),                               # 2 -> 4
            insn(MOV64_REG, 1, 10),                           # 3 stack
            insn(LDX_DW, 7, 1),                               # 4 merge
            insn(JNE_REG, 9, 8, offset=-2),                   # 5 backedge -> 4
            insn(EXIT),
        ])
        count = len(program) // 8
        branch, target = bases.backedges(program, 0, count)[0]
        uses = bases.loop_body_bases(program, 0, count, branch, target)
        self.assertEqual(dict(uses), {bases.UNKNOWN: 1})

    # --- backedge detection ------------------------------------------------

    def test_a_forward_jump_is_not_a_backedge(self):
        program = b''.join([insn(JEQ_IMM, 1, offset=1), insn(MOV64_IMM, 0),
                            insn(EXIT)])
        self.assertEqual(bases.backedges(program, 0, 3), [])

    def test_a_self_loop_is_a_backedge(self):
        program = b''.join([insn(JNE_REG, 9, 8, offset=-1), insn(EXIT)])
        self.assertEqual(bases.backedges(program, 0, 2), [(0, 0)])

    def test_ldimm64_second_words_are_not_instruction_starts(self):
        program = b''.join([insn(LDDW, 1, immediate=7), insn(0), insn(EXIT)])
        self.assertEqual(bases.instruction_starts(program, 0, 3), [0, 2])


if __name__ == '__main__':
    unittest.main(verbosity=2)
