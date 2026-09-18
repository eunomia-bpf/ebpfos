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

    def test_the_admitted_site_is_unobservable(self):
        """It is admitted because its only dereference goes through a cast.

        The gate log shows the verifier typing the base `arena` at 16090
        immediately after `addr_space_cast`, and proving no bound on it.
        """
        self.assertTrue(request.bpf_projected_constant_is_unobservable(
            self.code, self.owner(),
            KFREE_OFFSET + KFREE_COPY_INDEX * 8, KFREE_COPY_REGISTER))


if __name__ == '__main__':
    unittest.main(verbosity=2)
