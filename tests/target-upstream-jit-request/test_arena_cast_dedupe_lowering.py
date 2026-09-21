"""Executable back-edge behaviour of the arena cast dedupe + lowering.

``dedupe_arena_pointer_casts`` drops a second cast on the same register
only when the branch targets and the register writes between the two cast
sites prove the earlier cast still holds.  The decision is a pure window
test: a branch target inside ``range(earlier + 1, position + 1)`` or any
write to the register inside ``range(earlier, position)`` keeps the
second cast; everything unproved keeps it too.  The write check counts
the instruction at the first cast site itself: a self-load (``LDX r0,
r0``) or an LDT_DW pair half writes the register, so the byte-copy loop
shapes -- which always load before the second use -- keep their second
cast through the write check even when no branch target falls inside the
window.  These pins exercise both branches of the drop rule: the no-write
shapes pin the target-window boundary (targets ``{earlier+1 ..
position}`` keep, targets outside it drop), and the load-in-window and
LDT-pair shapes pin the write-check boundary that forces a keep for
every back-edge target position.

``apply_arena_pointer_lowering`` inserts the LDT_DW arena binder and one
self-cast at the surviving cast site and recomputes every jump
displacement.  A jump that targets an instruction with an inserted cast
must land on the inserted cast (the re-entry path re-executes it before
the load), while a jump that targets a plain instruction lands on the
``old_to_new`` image.  The lowering pins check the exact rebuilt bytes:
the LDT_DW head, the inserted cast, and both remap paths, byte for byte.
"""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_upstream_jit_request as request  # noqa: E402

MOV64_REG, MOV64_IMM, LDT_DW, EXIT = 0xbf, 0xb7, 0x18, 0x95
LDX_DW, STX_B, JA, JA32, JEQ_IMM = 0x79, 0x73, 0x05, 0x06, 0x15
CAST_OFF = 1  # BPF_ADDR_SPACE_CAST


def instruction(opcode, destination=0, source=0, offset=0, immediate=0):
    return struct.pack('<BBhi', opcode,
                       (destination & 15) | ((source & 15) << 4),
                       offset, immediate)


def program(*instructions):
    return b''.join(instructions)


def back_edge(edge, position, target):
    """Encode a jump at ``position`` landing on ``target``.

    JA and JEQ carry the displacement in the offset field; JA32 carries it
    in the immediate field, matching the tool's static target scan.
    """
    displacement = target - position - 1
    if edge == JA32:
        return instruction(JA32, immediate=displacement)
    return instruction(edge, offset=displacement)


class BackEdgeCastDedupeTests(unittest.TestCase):
    def dedupe(self, body, casts):
        return request.dedupe_arena_pointer_casts(bytearray(body), casts)

    def no_write_shape(self, back_edge):
        """Stores as the cast sites: no write inside the window.

        Positions: 0 entry, 1 store (cast site A), 2 store, 3 store
        (cast site B), 4 JEQ r0,0,off 1, 5 EXIT, 6 back edge.  The
        write check over ``range(1, 3)`` sees two stores, which are not
        writes, so the branch-target window ``range(2, 4)`` = {2, 3} is
        the decider.
        """
        return program(
            instruction(MOV64_REG, 0, 6),
            instruction(STX_B, 0, 2, offset=0),
            instruction(STX_B, 0, 2, offset=1),
            instruction(STX_B, 0, 2, offset=2),
            instruction(JEQ_IMM, 0, 0, offset=1),
            instruction(EXIT),
            back_edge)

    def target_inside_window_keeps_the_cast(self, edge, target):
        # A back-edge target inside the window means a path reaches the
        # second cast site without the first cast, so the second cast
        # must survive.
        body = self.no_write_shape(back_edge(edge, 6, target))
        self.assertEqual(self.dedupe(body, [(1, 0), (3, 0)]),
                         [(1, 0), (3, 0)])
    def test_ja_target_inside_window_keeps_the_cast(self):
        self.target_inside_window_keeps_the_cast(JA, 2)
        self.target_inside_window_keeps_the_cast(JEQ_IMM, 3)
        self.target_inside_window_keeps_the_cast(JA32, 2)

    def target_outside_window_drops_the_cast(self, edge, target):
        # Every branch target lands outside the window, so the first
        # cast still holds on every path and the second is dropped.
        body = self.no_write_shape(back_edge(edge, 6, target))
        self.assertEqual(self.dedupe(body, [(1, 0), (3, 0)]), [(1, 0)])

    def test_ja_target_outside_window_drops_the_cast(self):
        self.target_outside_window_drops_the_cast(JA, 4)
        self.target_outside_window_drops_the_cast(JA, 5)
        # The back edge targeting its own site is still outside the
        # window: the drop is a window test, not a loop detection.
        self.target_outside_window_drops_the_cast(JA, 6)
        self.target_outside_window_drops_the_cast(JEQ_IMM, 5)
        self.target_outside_window_drops_the_cast(JA32, 5)

    def test_load_in_window_keeps_the_cast_for_every_target(self):
        # The LDX self-load at position 2 writes r0, so the write check
        # keeps the second cast for every back-edge target position: the
        # loop re-entry reloads the register, so the earlier cast cannot
        # be proven to still hold.
        shape = program(
            instruction(MOV64_REG, 0, 6),
            instruction(STX_B, 0, 2, offset=0),
            instruction(LDX_DW, 0, 0),
            instruction(STX_B, 0, 2, offset=1),
            instruction(JEQ_IMM, 0, 0, offset=1),
            instruction(EXIT))
        for edge, target in ((JA, 0), (JA, 6), (JEQ_IMM, 6), (JA32, 6)):
            body = self.dedupe(
                shape + back_edge(edge, 6, target),
                [(1, 0), (3, 0)])
            self.assertEqual(body, [(1, 0), (3, 0)])

    def test_lddw_pair_straddling_the_window_keeps_the_cast(self):
        # An LDT_DW pair straddling positions 2 and 3: both halves count
        # as writes to r0 (the load class and the zero filler half both
        # resolve to the destination register), so the dedupe
        # conservatively keeps the second cast even though no branch
        # target falls inside the window.  This is the documented
        # boundary of the write check, not a branch decision.
        shape = program(
            instruction(MOV64_REG, 0, 6),
            instruction(STX_B, 0, 2, offset=0),
            instruction(LDT_DW, 0, 0, immediate=1),
            instruction(0, 0, 0, 0),  # LDT_DW filler half
            instruction(STX_B, 0, 2, offset=2),
            instruction(JEQ_IMM, 0, 0, offset=1),
            instruction(EXIT))
        for edge, target in ((JA, 0), (JA, 6), (JEQ_IMM, 6)):
            body = self.dedupe(
                shape + back_edge(edge, 7, target),
                [(1, 0), (4, 0)])
            self.assertEqual(body, [(1, 0), (4, 0)])


class BackEdgeCastLoweringTests(unittest.TestCase):
    def rebuilt(self, body):
        total = len(body) // 8
        return [struct.unpack_from('<BBhi', body, i * 8)
                for i in range(total)]

    def test_jump_targeting_the_cast_lands_on_the_inserted_cast(self):
        # Both the JEQ loop condition and the back edge target the cast
        # site (old 1, the load): after the lowering rebuilds the
        # program their displacements must be recomputed to land on the
        # inserted cast, so the re-entry path executes the cast before
        # the load.  Pin the whole rebuilt program byte for byte.
        body = bytearray(program(
            instruction(MOV64_REG, 0, 6),
            instruction(LDX_DW, 0, 0),
            instruction(STX_B, 0, 2, offset=0),
            instruction(JEQ_IMM, 0, 0, offset=-3),   # old target 1
            instruction(EXIT),
            instruction(STX_B, 0, 2, offset=0),
            instruction(JA, offset=-6),               # old target 1
        ))
        count, old_to_new, _ = request.apply_arena_pointer_lowering(
            body, arena_slot=4, casts=[(1, 0)])
        self.assertEqual(count, 1)
        self.assertEqual(old_to_new, [2, 4, 5, 6, 7, 8, 9])
        self.assertEqual(self.rebuilt(body), [
            (LDT_DW, (1 << 4) | 0, 0, 4),            # 0: arena binder
            (0, 0, 0, 0),                              # 1: binder second
            (MOV64_REG, (6 << 4) | 0, 0, 0),        # 2
            (MOV64_REG, 0, CAST_OFF, 1),              # 3: inserted cast
            (LDX_DW, 0, 0, 0),                        # 4
            (STX_B, (2 << 4) | 0, 0, 0),             # 5
            (JEQ_IMM, 0, -4, 0),                      # 6: target 3
            (EXIT, 0, 0, 0),                           # 7
            (STX_B, (2 << 4) | 0, 0, 0),            # 8
            (JA, 0, -7, 0),                            # 9: target 3
        ])

    def test_jump_targeting_a_plain_instruction_lands_on_the_image(self):
        # The same shape with both jumps targeting the stores (old 2
        # and old 5): the displacements are recomputed against the
        # ``old_to_new`` image instead of the cast site.
        body = bytearray(program(
            instruction(MOV64_REG, 0, 6),
            instruction(LDX_DW, 0, 0),
            instruction(STX_B, 0, 2, offset=0),
            instruction(JEQ_IMM, 0, 0, offset=-2),   # old target 2
            instruction(EXIT),
            instruction(STX_B, 0, 2, offset=1),
            instruction(JA, offset=-2),               # old target 5
        ))
        count, old_to_new, _ = request.apply_arena_pointer_lowering(
            body, arena_slot=4, casts=[(1, 0)])
        self.assertEqual(count, 1)
        self.assertEqual(old_to_new, [2, 4, 5, 6, 7, 8, 9])
        self.assertEqual(self.rebuilt(body), [
            (LDT_DW, (1 << 4) | 0, 0, 4),
            (0, 0, 0, 0),
            (MOV64_REG, (6 << 4) | 0, 0, 0),
            (MOV64_REG, 0, CAST_OFF, 1),
            (LDX_DW, 0, 0, 0),
            (STX_B, (2 << 4) | 0, 0, 0),
            (JEQ_IMM, 0, -2, 0),                      # target new 5
            (EXIT, 0, 0, 0),
            (STX_B, (2 << 4) | 0, 1, 0),
            (JA, 0, -2, 0),                            # target new 8
        ])


if __name__ == '__main__':
    unittest.main(verbosity=2)
