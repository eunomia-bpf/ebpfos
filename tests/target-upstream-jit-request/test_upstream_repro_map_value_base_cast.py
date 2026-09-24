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
``ADDR_SPACE_CAST`` **only** where the store base register is ``WORD``
(the class produced by a 64/32-bit ``LDX`` through an *addressable*
base).  A raw ``PSEUDO_MAP_VALUE`` register is not ``WORD``: slots 1/2
are classified ``MPV`` and every other slot (3 pcpu info, 4 percpu
arena) is ``PLAIN``; and an ``ADD`` of ``map_value + unbounded scalar``
keeps the base ``MPV``/``PLAIN``, never ``WORD``.  So a byte-store
through a raw map_value base is never cast, and the verifier rejects it.

This fixture hand-packs the three base shapes as raw ``BPF`` instruction
streams and runs the packer's own scan on each (extracted by AST, so the
test is hermetic and never triggers the build pipeline).  It pins, in
isolation:

* P1 raw slot-4 ``PSEUDO_MAP_VALUE`` base  -> **no** cast (the miss).
* P2 reloaded word base (``LDX_DW`` through an addressable slot) ->
  exactly **one** cast at the byte-store (the accepted wide-tier shape).
* P3 ``map_value + unbounded scalar`` base -> **no** cast (proves the
  ``ADD`` arm ``kfree``'s ``r1 += r2`` uses cannot self-generate the
  ``WORD`` class the cast arm requires).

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

# P3: map_value + unbounded-scalar base.  The ``ADD`` arm keeps the base
# ``MPV`` (the strongest operand), never ``WORD``.
P3 = (
    lddw_map_value(1, 1) +        # r1 = PSEUDO_MAP_VALUE(1)   scan: MPV
    insn(0xb7, 2, 0, 0x11) +      # r2 = 0x11  (unbounded addend)
    insn(0x0f, (2 << 4) | 1, 0, 0) +   # r1 += r2   base stays MPV, not WORD
    insn(0x73, (2 << 4) | 1, 0, 0) +   # *(u8 *)(r1 + 0) = r2   base MPV -> no cast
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

    def test_map_value_plus_scalar_base_gets_no_cast(self):
        # P3: an ADD of map_value and an unbounded scalar keeps the base
        # MPV (not WORD), so kfree's ``r1 += r2`` byte-store path is also
        # never cast.  Confirms the arithmetic arm cannot self-generate the
        # WORD class the cast arm requires.
        self.assertEqual(load_scan()(bytearray(P3)), [])


if __name__ == "__main__":
    unittest.main()
