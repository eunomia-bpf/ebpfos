#!/usr/bin/env python3
"""Standalone BPF-level reproducer: the map_value-base cast gap.

The 2026-09-18 KVM gate rejects the ``kfree`` dynamic ``init_on_free``
byte-store (``results/exp-anyconst-kvm-20260918/stdout.log:272-274``):
the pinned verifier reaches the byte-store ``*(u8 *)(r0 + 0) = r2`` in a
frame whose ``R0`` is a *raw* slot-4 ``map_value`` (``ks=4``, unbounded)
and reports ``R0 unbounded memory access``.  The accepted sibling frame
holds the same store base as an ``arena`` because the wide tier (packed
insns 134050 / 134076-134081) first *reloads* the base word (``r4 =
LDX_DW(fp-24)``) and then casts it.

The packer's ``arena_pointer_load_casts`` scan inserts an
``ADDR_SPACE_CAST`` where the memory base is addressable: a 64/32-bit
``LDX`` through an *addressable* base yields the ``WORD`` class and the
following load/store is cast, and an ``ADDR`` whose destination register
holds ``MPV`` (slots 1/2 ``PSEUDO_MAP_VALUE``), ``WORD``, or ``MIXED``
gets a cast *before* the add so the destination becomes ``PTR_TO_ARENA``
and the pinned verifier's bound check (``adjust_reg_min_max_vals`` arena
branch) admits the unbounded-min addend.  A raw slot-4 ``PSEUDO_MAP_VALUE``
register is classified ``PLAIN`` (not addressable) and still gets no
cast; that is the remaining frontier miss.

This fixture hand-packs the base shapes as raw ``BPF`` instruction
streams and runs the packer's own scan on each (extracted by AST, so the
test is hermetic and never triggers the build pipeline).  It pins,
in isolation:

* P1 raw slot-4 ``PSEUDO_MAP_VALUE`` base  -> **no** cast (the miss).
* P2 reloaded word base (``LDX_DW`` through an addressable slot) ->
  exactly **one** cast at the byte-store (the accepted wide-tier shape).
* P3 ``map_value + unbounded scalar`` ADD (``r1 += r2``) -> exactly
  **one** cast *before* the ADD.  The pre-ADD cast flips the destination
  to ``PTR_TO_ARENA`` so the verifier's pointer-arithmetic bound check
  (``adjust_reg_min_max_vals`` arena branch) admits the unbounded-min
  addend; the later store through the register then needs no further
  cast.  This is the packed memcpy byte-copy loop's shape
  (``r0 = src(MPV); r0 += counter``), which the ADD detector now closes.
* P4 plain-scalar dst / map_value src SUB (``r5 -= r4``, the packed
  insn-26077 shape: ``dst`` reloaded through the stack, ``src`` a raw
  slot-1 map value) -> exactly **one** cast of the *source* register
  before the ALU.  Casting the destination would join two pointer
  classes, which the pinned verifier rejects outright; casting the
  source makes it ``PTR_TO_ARENA`` and the arena early exit admits any
  ALU with no bound check (``adjust_reg_min_max_vals``,
  verifier.c:15774-15791), while the pinned x86 JIT leaves the
  ``imm == 1`` self-cast a no-op.
* P5 stack-reloaded (``WORD``) dst / map_value src SUB -> the same
  single source cast; a reloaded word is the verifier's ordinary
  scalar (unbounded min), so the destination gate keeps it.
* P6 two map_value operands -> **no** source cast: the two-pointer
  shape would need an arena on one side and is out of the scan's
  scope (documented, not silently admitted).

Attribution: the rejection is *correct upstream-verifier behavior* for an
unbounded store through a ``PTR_TO_MAP_VALUE``; the gap is on the
transformation side, which must pass the byte-tier base as a reloaded
word (P2's shape) rather than a raw map_value register.  No verifier,
JIT, or LLVM change is required.
"""

import ast
import bisect
import collections
import pathlib
import struct
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent.parent
PACKER = REPO / "tools" / "component-gen" / "target_upstream_jit_request.py"


def load_scan():
    """Return the packer's ``arena_pointer_load_casts`` via AST extraction.

    A plain import of the packer runs its top level (sibling-module
    imports plus the CLI request pipeline).  Extracting the constant
    table and the function body keeps this fixture hermetic.
    """
    source = PACKER.read_text()
    tree = ast.parse(source)
    chunks = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and (
                    t.id.startswith("BPF_") or t.id in {"PLAIN", "STATE_LEN"})
                for t in node.targets):
            chunks.append(ast.unparse(node))
        if (isinstance(node, ast.FunctionDef)
                and node.name == "arena_pointer_load_casts"):
            chunks.append(ast.unparse(node))
    exec_globals = {"struct": struct, "Any": object, "bisect": bisect, "collections": collections}
    exec(compile("\n".join(chunks), "scan", "exec"), exec_globals)
    return exec_globals["arena_pointer_load_casts"]


def insn(code, ops, off, imm):
    return struct.pack("<BBhi", code, ops & 0xff, off, imm)


def lddw_map_value(dst, slot):
    # First word carries the pseudo in the high nibble and the slot index in
    # ``immediate`` (the packer encodes the map slot, not a pointer, there);
    # the second word is the high half.
    return insn(0x18, (2 << 4) | dst, 0, slot) + insn(0, 0, 0, 0)


# P1: byte-store through a raw slot-4 PSEUDO_MAP_VALUE register base.
P1 = (
    lddw_map_value(1, 4) +        # r1 = PSEUDO_MAP_VALUE(4)   scan: PLAIN
    insn(0xb7, 2, 0, 0x11) +      # r2 = 0x11
    insn(0x73, (2 << 4) | 1, 0, 0) +   # *(u8 *)(r1 + 0) = r2   base PLAIN -> no cast
    insn(0x95, 0, 0, 0)          # exit
)

# P2: reloaded-word base.  An addressable slot-1 word is spilled and reloaded
# through the stack (``LDX_DW`` -> ``WORD``), then byte-stored.  This is the
# wide-tier's 134050/134078 shape.
P2 = (
    lddw_map_value(1, 1) +        # r1 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0x7b, (1 << 4) | 10, -24, 0) +   # *(u64 *)(fp - 24) = r1   slot=-24 <- MPV
    insn(0x79, (10 << 4) | 4, -24, 0) +   # r4 = *(u64 *)(fp - 24)   base MPV -> WORD
    insn(0xb7, 5, 0, 0) +         # r5 = 0
    insn(0x73, (5 << 4) | 4, 0, 0) +      # *(u8 *)(r4 + 0) = r5   base WORD -> cast
    insn(0x95, 0, 0, 0)          # exit
)

# P3: map_value + unbounded-scalar ADD.  The ``ADD`` arm keeps the
# destination ``MPV`` (the strongest operand), which the pre-ADD cast
# detector now treats as addressable -- the packed memcpy byte-copy
# loop's shape.
P3 = (
    lddw_map_value(1, 1) +        # r1 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0xb7, 2, 0, 0x11) +      # r2 = 0x11  (unbounded addend)
    insn(0x0f, (2 << 4) | 1, 0, 0) +   # r1 += r2   base MPV -> pre-ADD cast
    insn(0x73, (2 << 4) | 1, 0, 0) +   # *(u8 *)(r1 + 0) = r2   still MPV -> no cast
    insn(0x95, 0, 0, 0)          # exit
)

# P4: plain-scalar dst / map_value src SUB.  The ``dst -= src`` whose
# destination is an ordinary stack-reloaded scalar and whose source is a raw
# slot-1 map value -- the packed insn-26077 shape (``r3 -= r0`` with
# ``R0=map_value(ks=4)``, ``R3=scalar``).  The source cast makes the map
# value ``PTR_TO_ARENA``; the pinned x86 JIT leaves the ``imm == 1`` self-cast
# a no-op, so the executed value is the source's own address.
P4 = (
    lddw_map_value(4, 1) +         # r4 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0x79, (10 << 4) | 5, -32, 0) +   # r5 = *(u64 *)(fp - 32)   base PLAIN
    insn(0x1f, (4 << 4) | 5, 0, 0) +   # r5 -= r4   plain dst -> source cast
    insn(0x95, 0, 0, 0)          # exit
)

# P5: stack-reloaded (``WORD``) dst / map_value src SUB.  A word reloaded
# through an addressable slot is the verifier's ordinary scalar (unbounded
# min), so the destination gate keeps it and the source gets the cast.
P5 = (
    lddw_map_value(4, 1) +         # r4 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0x7b, (10 << 4) | 4, -24, 0) +   # *(u64 *)(fp - 24) = r4   slot=-24 <- MPV
    insn(0x79, (10 << 4) | 5, -24, 0) +   # r5 = *(u64 *)(fp - 24)   base MPV -> WORD
    insn(0x1f, (4 << 4) | 5, 0, 0) +   # r5 -= r4   word dst -> source cast
    insn(0x95, 0, 0, 0)          # exit
)

# P6: two map_value operands.  A plain ``dst -= src`` with the destination
# itself an addressable map value is the two-pointer shape, which would need
# an arena on one side and is out of the source-cast detector's scope; the
# scan must not silently admit it.
P6 = (
    lddw_map_value(4, 1) +         # r4 = PSEUDO_MAP_VALUE(1)   scan: MPV
    lddw_map_value(5, 2) +        # r5 = PSEUDO_MAP_VALUE(2)   scan: MPV
    insn(0x1f, (4 << 4) | 5, 0, 0) +   # r5 -= r4   MPV dst -> no source cast
    insn(0x95, 0, 0, 0)          # exit
)

# P7: shift of a raw map_value destination.  ``r4 <<= 3`` (BPF_LSH64_IMM)
# whose destination is a raw slot-1 map value is the packed insn-26118 shape
# ("R2 pointer arithmetic with <<= operator prohibited", EACCES): the shift
# op-group reduces to ``adjust_ptr_min_max_vals`` ``default:`` for every
# pointer type but PTR_TO_ARENA.  The destination cast widens the class, so
# the pinned x86 JIT's no-op self-cast leaves the executed value the
# destination's own shift.
P7 = (
    lddw_map_value(4, 1) +         # r4 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0x67, 4, 0, 3) +           # r4 <<= 3   MPV dst -> destination cast
    insn(0x95, 0, 0, 0)          # exit
)

# P8: shift of a reloaded word destination.  A ``WORD`` register (a value
# reloaded through an addressable slot) is an ordinary scalar in the pinned
# verifier, so the shift is plain scalar ALU and needs no arena cast; the
# scan must not over-cast it the way the map_value case does.
P8 = (
    lddw_map_value(4, 1) +         # r4 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0x7b, (10 << 4) | 4, -24, 0) +   # *(u64 *)(fp - 24) = r4  slot <- MPV
    insn(0x79, (10 << 4) | 5, -24, 0) +   # r5 = *(u64 *)(fp - 24)  base MPV -> WORD
    insn(0x67, 5, 0, 3) +           # r5 <<= 3   WORD dst -> no cast
    insn(0x95, 0, 0, 0)          # exit
)

# P9: arithmetic shift of a raw map_value destination.  ``r4 = r4 >> 3``
# (BPF_ARSH64_IMM, class `0x80`) is the third shift op: the pinned verifier's
# ``adjust_ptr_min_max_vals`` ``default:`` rejects it identically to LSH/RSH
# for every pointer type but PTR_TO_ARENA, so the destination cast admits it
# just as the P7 left-shift does.
P9 = (
    lddw_map_value(4, 1) +         # r4 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0x87, 4, 0, 3) +           # r4 = r4 >> 3 (arith)  MPV dst -> cast
    insn(0x95, 0, 0, 0)          # exit
)


class MapValueBaseCastRepro(unittest.TestCase):
    # ``load_scan`` is called per test: it parses the packer once (~ms), and a
    # class attribute holding the function would bind as an instance method.
    def test_raw_map_value_base_gets_no_cast(self):
        # P1: a store through a raw slot-4 PSEUDO_MAP_VALUE register base is
        # never classified WORD, so the scan emits no cast and the pinned
        # verifier rejects the unbounded store.  This is the frontier miss.
        self.assertEqual(load_scan()(bytearray(P1)), [])

    def test_reloaded_word_base_gets_a_cast(self):
        # P2: reloading the base word (LDX_DW through an addressable slot)
        # yields WORD, so the scan inserts exactly one cast at the byte-store.
        # This is the wide tier's accepted shape and the sound fix target.
        self.assertEqual(load_scan()(bytearray(P2)), [(5, 4)])

    def test_map_value_plus_scalar_base_gets_pre_add_cast(self):
        # P3: an ADD of map_value and an unbounded scalar keeps the
        # destination MPV, so the scan inserts exactly one cast before
        # the ADD -- the packed memcpy byte-copy loop's shape
        # (``r0 = src(MPV); r0 += counter``).  The store through the
        # register afterward still sees MPV and gets no second cast.
        self.assertEqual(load_scan()(bytearray(P3)), [(3, 1)])

    def test_plain_dst_map_value_src_sub_gets_source_cast(self):
        # P4: a SUB whose destination is an ordinary stack-reloaded scalar
        # (PLAIN) and whose source is a raw slot-1 map value trips the
        # pinned verifier's unbounded-min bound check; the destination's
        # class cannot rescue it (a cast would join two pointer
        # classes), so the scan inserts exactly one cast of the *source*
        # register before the SUB.  This is the packed insn-26077 shape.
        self.assertEqual(load_scan()(bytearray(P4)), [(3, 4)])

    def test_word_dst_map_value_src_sub_gets_source_cast(self):
        # P5: the same SUB with a stack-reloaded word destination
        # (``LDX_DW`` through an addressable slot -> ``WORD``).  A
        # reloaded word is the verifier's ordinary scalar (unbounded
        # min), so the destination gate keeps it and the source gets the
        # single cast.
        self.assertEqual(load_scan()(bytearray(P5)), [(4, 4)])

    def test_map_value_dst_sub_gets_no_source_cast(self):
        # P6: a SUB whose destination is itself an addressable map value
        # is the two-pointer shape, which the source-cast detector keeps
        # out of scope (casting the source would join two pointer
        # classes, which the pinned verifier rejects); the scan inserts
        # no source cast for it.
        self.assertEqual(load_scan()(bytearray(P6)), [])

    def test_map_value_dst_shift_gets_destination_cast(self):
        # P7: a left-shift of a raw slot-1 map value is the packed
        # insn-26118 shape; the shift op-group is rejected for every
        # pointer type but PTR_TO_ARENA, so the scan inserts exactly one
        # destination cast before the shift.
        self.assertEqual(load_scan()(bytearray(P7)), [(2, 4)])

    def test_word_dst_shift_gets_no_cast(self):
        # P8: a left-shift of a reloaded word (``WORD``) is plain scalar ALU
        # in the pinned verifier, so the shift-destination detector keeps
        # it out of the cast set; the scan inserts no cast.
        self.assertEqual(load_scan()(bytearray(P8)), [])

    def test_map_value_dst_ashift_gets_destination_cast(self):
        # P9: an arithmetic right-shift of a raw slot-1 map value (class
        # `0x80`) is the third member of the shift op group; the detector's
        # full ``BPF_SHIFT_ALU_OPS`` set admits it with exactly one
        # destination cast, matching the left-shift case.
        self.assertEqual(load_scan()(bytearray(P9)), [(2, 4)])


if __name__ == "__main__":
    unittest.main()
