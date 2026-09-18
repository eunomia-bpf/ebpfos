"""Pin when a verifier-only constant projection is sound.

`verifier_pointer_copy_scalarizations` rewrites a packed `MOV64_REG dst, src`
into `MOV64_IMM dst, 0`. The request's bytes are what the upstream verifier
admits and the x86 JIT freezes, but the successor workload does not execute
them: `target_successor_executor.py` reads `successor-code.bin` from the load
image (line 3119) and interprets that canonical BPF, so at the projected sites
the machine holds the original register copy. That is what makes the technique
a verifier-only projection instead of a bypass -- *iff* no verifier conclusion
about the constant is relied upon by a later check whose subject is the
restored value.

`bpf_projected_constant_is_unobservable` is the walk that decides this per
site. These tests pin the decision at each consumer that would make the
substitution observable, and they pin the one shape that makes it harmless:
a dereference through `addr_space_cast`, where the verifier checks no bound at
all and types the base `arena` from the cast rather than from the value.

The real-site cases use component `sha256:232eb628...` at canonical offset
324992 (`successor-code`), the inlined `__phys_addr_nodebug` interior of
`kfree`, whose copy at body index 13 is admitted by the shipped gate
(`results/upstream-jit-guarded-kvm-20260918`).
"""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_upstream_jit_request as request  # noqa: E402

MOV64_REG, MOV64_IMM, LDDW, EXIT = 0xbf, 0xb7, 0x18, 0x95
RSH64_IMM, ADD64_REG, LDX_DW, LDX_W, STX_DW, CALL = 0x77, 0x0f, 0x79, 0x61, 0x7b, 0x85
JEQ_IMM, JGT_IMM = 0x15, 0x2d
KERNEL_CODE = (ROOT / '.build/selfhost-successor-load-image-published-roots-20260910'
               / 'successor-code.bin')
KFREE_OFFSET, KFREE_BYTES = 324992, 728
KFREE_COPY_INDEX, KFREE_COPY_REGISTER = 13, 2
# The canonical body holds no BPF_ADDR_SPACE_CAST; the packer inserts one
# before the `r2 = *(u64 *)(r1 + 8)` at body index 26, which is what makes the
# only dereference the projected value reaches an arena access.
KFREE_ARENA_CAST_USE, KFREE_ARENA_CAST_BASE = 26, 1


def instruction(opcode, destination=0, source=0, offset=0, immediate=0):
    return struct.pack('<BBhi', opcode,
                       (destination & 15) | ((source & 15) << 4),
                       offset, immediate)


def unobservable(body, place_index, register):
    owner = {'id': 'probe', 'arena_offset': 0, 'bytes': len(body)}
    return request.bpf_projected_constant_is_unobservable(
        body, owner, place_index * 8, register)


class ProjectedConstantObservabilityTests(unittest.TestCase):
    """Every consumer that would let the constant change a verifier conclusion."""

    def test_branch_condition_is_observable(self):
        """The verifier explores only the arm the constant selects."""
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),          # 1 <- projected
            instruction(JEQ_IMM, 2, offset=1),     # 2 reads it
            instruction(EXIT),
            instruction(EXIT),
        ))
        self.assertFalse(unobservable(body, 1, 2))

    def test_register_comparison_is_observable(self):
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),          # 1 <- projected
            instruction(JGT_IMM, 2, immediate=7, offset=1),
            instruction(EXIT),
            instruction(EXIT),
        ))
        self.assertFalse(unobservable(body, 1, 2))

    def test_store_is_observable(self):
        """A spill records the constant in the verifier's stack state."""
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),          # 1 <- projected
            instruction(STX_DW, 10, 2, offset=-8),
            instruction(EXIT),
        ))
        self.assertFalse(unobservable(body, 1, 2))

    def test_call_argument_is_observable(self):
        """The callee's range checks would be made against the constant."""
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),          # 1 <- projected
            instruction(MOV64_REG, 1, 2),
            instruction(CALL, immediate=4),
            instruction(EXIT),
        ))
        self.assertFalse(unobservable(body, 1, 2))

    def test_returned_value_is_observable(self):
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),          # 1 <- projected
            instruction(MOV64_REG, 0, 2),
            instruction(EXIT),
        ))
        self.assertFalse(unobservable(body, 1, 2))

    def test_pointer_arithmetic_dereference_is_observable(self):
        """A load through `map_value + scalar` proves the offset for the constant."""
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),          # 1 <- projected
            instruction(RSH64_IMM, 2, immediate=3),
            instruction(MOV64_REG, 1, 2),
            instruction(LDX_DW, 3, 1, offset=0),   # dereference base
            instruction(EXIT),
        ))
        self.assertFalse(unobservable(body, 1, 2))

    def test_unknown_range_makes_the_projection_harmless(self):
        """Once the verifier holds a full unknown range for the *source*, its
        conclusions cover every concrete value including the restored one, so a
        dereference through it is admitted.

        This is the real shape at the admitted `kfree` site: the base register
        is refilled by a load (`mark_reg_unknown`) before the projected value is
        added to it, and the gate log shows the verifier typing it `scalar()`
        with a full range at 16088-16089. The projected constant therefore
        cannot change the conclusion, and the base is then typed `arena` by
        `addr_space_cast` at 16090.
        """
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),          # 1 <- projected
            instruction(RSH64_IMM, 2, immediate=3),
            instruction(LDDW, 1, immediate=0),     # 3..4 r1 = a map_value slot
            instruction(0),
            instruction(LDX_DW, 1, 1, offset=0),   # 5 r1 = *(r1) -> full unknown
            instruction(ADD64_REG, 1, 2),          # 6 unknown + taint stays unknown
            instruction(MOV64_REG, 1, 1, offset=request.BPF_ADDR_SPACE_CAST,
                        immediate=1),
            instruction(LDX_W, 3, 1, offset=0),
            instruction(EXIT),
        ))
        self.assertTrue(unobservable(body, 1, 2))


class ArenaDereferenceTests(unittest.TestCase):
    """The one dereference shape the verifier does not bound."""

    def test_arena_cast_dereference_is_harmless(self):
        """`addr_space_cast` types the base `arena` from the cast, not the value,
        and the x86 JIT confines the address to the arena region."""
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),                    # 1 <- projected
            instruction(RSH64_IMM, 2, immediate=3),
            instruction(ADD64_REG, 1, 2),
            instruction(MOV64_REG, 1, 1, offset=request.BPF_ADDR_SPACE_CAST,
                        immediate=1),
            instruction(LDX_W, 3, 1, offset=0),
            instruction(EXIT),
        ))
        self.assertTrue(unobservable(body, 1, 2))

    def test_the_same_dereference_without_the_cast_is_refused(self):
        """Control: remove the cast and the base is an ordinary bounded pointer."""
        body = b''.join((
            instruction(MOV64_REG, 6, 1),
            instruction(MOV64_REG, 2, 6),                    # 1 <- projected
            instruction(RSH64_IMM, 2, immediate=3),
            instruction(ADD64_REG, 1, 2),
            instruction(LDX_W, 3, 1, offset=0),
            instruction(EXIT),
        ))
        self.assertFalse(unobservable(body, 1, 2))


class ValueReasoningRegressionTests(unittest.TestCase):
    """The walk must not decide what the verifier believes about a value.

    An earlier version carried a `BPF_LAUNDERING_ALU64` lattice that dropped
    the obligation once a register looked like a full unknown range. It
    modelled `r3 *= 0` as leaving `r3` unknown, so a projected constant could
    launder itself through `r2 += r3` and then fold a branch. Every way of
    writing zero is one hole; the lattice is gone rather than patched.
    """

    def walk(self, *body):
        blob = b''.join(body)
        owner = {'id': 'probe', 'arena_offset': 0, 'bytes': len(blob)}
        return request.bpf_projected_constant_is_unobservable(blob, owner, 0, 2)

    def zeroed_then_branched(self, zeroing):
        return self.walk(
            instruction(MOV64_REG, 2, 6),        # projected to r2 = 0
            instruction(0x79, 3, 1),             # r3 = *(u64 *)(r1 + 0)
            zeroing,                             # r3 becomes exactly zero
            instruction(0x0f, 2, 3),             # r2 += r3
            instruction(0x15, 2, offset=1),      # if r2 == 0 goto +1
            instruction(0x79, 4, 2),             # never verified
            instruction(EXIT))

    def test_multiply_by_zero_no_longer_launders(self):
        self.assertFalse(self.zeroed_then_branched(
            instruction(0x27, 3, immediate=0)))          # r3 *= 0

    def test_other_ways_of_writing_zero_do_not_launder_either(self):
        for zeroing in (instruction(0xaf, 3, 3),         # r3 ^= r3
                        instruction(0x1f, 3, 3),         # r3 -= r3
                        instruction(0x57, 3, immediate=0),   # r3 &= 0
                        instruction(0xb7, 3, immediate=0),   # r3 = 0
                        instruction(0x77, 3, immediate=63)): # r3 >>= 63
            self.assertFalse(self.zeroed_then_branched(zeroing), zeroing.hex())

    def test_a_genuinely_unknown_addend_is_also_refused(self):
        """No laundering escape at all, so even this conservative case goes."""
        self.assertFalse(self.walk(
            instruction(MOV64_REG, 2, 6),
            instruction(0x79, 3, 1),
            instruction(0x0f, 2, 3),
            instruction(0x15, 2, offset=1),
            instruction(0xb7, 4, immediate=1),
            instruction(EXIT)))

    def test_the_lattice_is_gone(self):
        for name in ('bpf_unknown_scalar_registers_before',
                     'BPF_LAUNDERING_ALU64'):
            self.assertFalse(hasattr(request, name), name)


class RealSiteTests(unittest.TestCase):
    """The site the shipped gate admits, checked against the canonical bytes."""

    @classmethod
    def setUpClass(cls):
        if not KERNEL_CODE.is_file():
            raise unittest.SkipTest('frozen successor code image is absent')
        cls.code = KERNEL_CODE.read_bytes()

    def owner(self):
        return {'id': 'sha256:232eb628', 'arena_offset': KFREE_OFFSET,
                'bytes': KFREE_BYTES}

    def test_the_canonical_copy_is_still_the_register_move(self):
        """The executed image keeps `r2 = r6`; only the request holds `r2 = 0`."""
        self.assertEqual(
            self.code[KFREE_OFFSET + KFREE_COPY_INDEX * 8:
                      KFREE_OFFSET + (KFREE_COPY_INDEX + 1) * 8],
            instruction(MOV64_REG, KFREE_COPY_REGISTER, 6))

    def test_the_canonical_body_alone_is_refused(self):
        """No cast exists in the executed image, so on those bytes the value
        reaches a bare map-value base at body index 26."""
        self.assertFalse(request.bpf_projected_constant_is_unobservable(
            self.code, self.owner(),
            KFREE_OFFSET + KFREE_COPY_INDEX * 8, KFREE_COPY_REGISTER))

    def test_the_packers_cast_is_not_enough_the_value_escapes_the_frame(self):
        """Granting the cast at 26 only moves the refusal to body index 38,
        a BPF_PSEUDO_CALL with the derived page pointer live in r1.

        The callee is verified as its own frame with that argument, so the
        projected constant shapes a proof this walk cannot see. This is the
        site `ebcf6ed` admits; it is admissible only under the laundering
        escape that the `r3 *= 0` counterexample disproved.
        """
        self.assertFalse(request.bpf_projected_constant_is_unobservable(
            self.code, self.owner(),
            KFREE_OFFSET + KFREE_COPY_INDEX * 8, KFREE_COPY_REGISTER,
            frozenset({(KFREE_ARENA_CAST_USE, KFREE_ARENA_CAST_BASE)})))
        opcode, registers = struct.unpack_from(
            '<BB', self.code, KFREE_OFFSET + 38 * 8)
        self.assertEqual((opcode, registers >> 4),
                         (0x85, request.BPF_PSEUDO_CALL))

    def test_a_cast_admits_a_site_whose_value_stays_in_the_frame(self):
        """The cast set is load-bearing: the same body, walked from a copy
        whose derived value never leaves the frame, is admitted only when the
        packer's cast is supplied."""
        body = b''.join([
            instruction(MOV64_REG, 2, 6),
            instruction(0x79, 3, 2),          # r3 = *(u64 *)(r2 + 0)
            instruction(0x95),
        ])
        owner = {'id': 'probe', 'arena_offset': 0, 'bytes': len(body)}
        self.assertFalse(request.bpf_projected_constant_is_unobservable(
            body, owner, 0, 2))
        self.assertTrue(request.bpf_projected_constant_is_unobservable(
            body, owner, 0, 2, frozenset({(1, 2)})))


if __name__ == '__main__':
    unittest.main(verbosity=2)
