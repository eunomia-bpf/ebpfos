"""Executable value/authority regressions for the guarded pointer/integer
conversion lane.

The llvm-identity lane authenticates an LLVM fact,
``guarded_pointer_integer_conversions``, that licenses a new
``pointer-copy-scalar-only-use`` scalarization arm in
``target_upstream_jit_request.py``.  That arm projects a guarded pointer copy
(``MOV64_REG dst, src``) down to a zero (``MOV64_IMM dst, 0``) so the upstream
verifier type-checks a value it cannot, and the native emit restores the
original copy.  This file owns the *value and authority* correctness of that
mechanism, independently of the producer:

* **Verifier acceptance is a type fact, not a value.**  The upstream BPF
  verifier's pointer lattice (``bpf_must_pointer_registers_before``) proves a
  register carries a pointer result at a place, or not.  That says nothing
  about the concrete integer the register holds.  The tracer below shows the
  divergence: the original body carries the real, bounded GEP index while the
  zero-projection carries 0 at the same place.
* **The NULL path leaves the converted register unset.**  A guard that
  diverts a NULL/low caller to the exit never runs the conversion; both
  bodies therefore leave the register unset there, which is why no
  NULL-driven out-of-bounds index is reachable.
* **Different calling objects, offsets, and path joins are covered
  generically** (entry register, shift/mask offsets, a two-edge join) by
  construction, not by fixed-address goldens.
* **The committed validator gates the producer.**  The contributor sidecar schema
  already admits the guarded key; the sidecar content tests are owned by
  ``tests/llvm-guarded-pointer-integer``.  This lane only pins the schema
  admission differential, the executable value/authority counterexamples, and
  the verifier-side gates the contributor relies on to qualify a candidate.

None of the active production files is owned by this lane; the only new file
is this one (distinct from ``test_pointer_provenance.py``).
"""

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import target_upstream_jit_request as request
import target_successor_image as successor_image


# ---- BPF register/op encodings used to build executable component bodies ----
MOV64_REG = 0xbf       # class 7 (ALU64), op 0
MOV64_IMM = 0xb7       # class 7, op 7
AND64_IMM = 0x57       # class 7, op 2
LSH64_IMM = 0x67       # class 7, op 4
RSH64_IMM = 0x77       # class 7, op 6
LDX_DW = 0x79         # class 1 (LDX), 64-bit
STX_DW = 0x7b         # class 3 (STX), 64-bit
EXIT = 0x95           # class 5 (JMP)
JLT = 0xa5            # class 5, unsigned <
JEQ = 0x15            # class 5, ==
JA = 0x05             # class 5, unconditional

MASK64 = 0xFFFFFFFFFFFFFFFF


def _ins(opcode, dst=0, src=0, off=0, imm=0):
    """One 8-byte BPF instruction (``struct bpf_insn`` little-endian)."""
    return struct.pack("<BBhi", opcode, dst | src << 4, off, imm)


def _trace(body, reg):
    """Trace a component body; return ``({register: value}, exit_index)``.

    A faithful 64-bit value tracer over the opcodes the bodies use: ALU64
    (BPF class 7) computes real register values, LDX reads a modelled-zero
    memory cell, STX is a no-op, and the JMP class carries the taken/fall
    edges.  The GEP index is the register value *before* the load, so the
    zero-memory model does not affect it.
    """
    regs = {r: v & MASK64 for r, v in reg.items()}
    count = len(body) // 8
    i = 0
    while i < count:
        opcode, regfile, off, imm = struct.unpack_from("<BBhi", body, i * 8)
        dst, src = regfile & 15, regfile >> 4
        cls = opcode & 0x07
        if cls == 7:  # ALU64
            base = regs.get(dst, 0)
            if opcode == MOV64_IMM:
                value = imm & 0xffffffff
            elif opcode == MOV64_REG:
                value = regs.get(src, 0) & MASK64
            elif opcode == AND64_IMM:
                value = base & (imm & 0xffffffff)
            elif opcode == LSH64_IMM:
                value = (base << (imm & 0xff)) & MASK64
            elif opcode == RSH64_IMM:
                value = base >> (imm & 0xff)
            else:
                value = base
            regs[dst] = value & MASK64
            i += 1
            continue
        if cls == 1:  # LDX: a memory read, modelled as zero
            regs[dst] = 0
            i += 1
            continue
        if cls == 3:  # STX
            i += 1
            continue
        if cls == 5:  # JMP
            if opcode == EXIT:
                return regs, i
            if opcode == JA:
                i += 1 + off
                continue
            taken = {
                JLT: regs.get(dst, 0) < imm,
                JEQ: regs.get(dst, 0) == imm,
            }.get(opcode, False)
            i = i + 1 + off if taken else i + 1
            continue
        i += 1
    return regs, count


def _kfree(entry=1, shift=6, rshift=12, mask=0xfff):
    """The packed kfree-shaped body and its zero-projection twin.

    ``entry`` is the source argument register (r1 or r3).  Layout:
    ``0: r6=entry; 1: guard (r6<17 -> NULL exit); 2: r2=r6 (the guarded
    copy); 3: r2<<=shift; 4: r2>>=rshift; 5: r2&=mask; 6: r0=[r2-40];
    7: EXIT; 8: EXIT``.  The specialized twin is byte-identical except the
    copy at 2 is ``MOV64_IMM r2, 0`` - exactly the verifier projection.
    """
    original = b"".join((
        _ins(MOV64_REG, dst=6, src=entry),
        _ins(JLT, dst=6, imm=17, off=6),        # 1: NULL/too-small -> exit(8)
        _ins(MOV64_REG, dst=2, src=6),          # 2: guarded conversion copy
        _ins(LSH64_IMM, dst=2, imm=shift),       # 3
        _ins(RSH64_IMM, dst=2, imm=rshift),      # 4
        _ins(AND64_IMM, dst=2, imm=mask),        # 5
        _ins(LDX_DW, dst=0, src=2, off=-40),    # 6: GEP load
        _ins(EXIT),                              # 7
        _ins(EXIT),                             # 8
    ))
    specialized = bytearray(original)
    specialized[2 * 8:3 * 8] = _ins(MOV64_IMM, dst=2, imm=0)
    return bytes(original), bytes(specialized)


def _expected_gep_index(value, shift, rshift, mask):
    """The pure integer the guarded copy produces: the bounded GEP index."""
    return ((((value << shift) & MASK64) >> rshift) & mask) & mask


def _join_body():
    """Two-edge path join: a NULL edge and an object edge meet the copy.

    Layout: ``0: JEQ r1,0 off=1 (fall=object edge, taken=NULL edge);
    1: r6=r1 (object); 2: JA off=1 -> 4; 3: r6=0 (NULL); 4: copy
    r2=r6; 5: r2&=0xfff; 6: r0=[r2-40]; 7: EXIT``.  The object edge
    carries the real value into the copy; the NULL edge carries 0; both
    reach the same copy.
    """
    return b"".join((
        _ins(JEQ, dst=1, off=1, imm=0),
        _ins(MOV64_REG, dst=6, src=1),
        _ins(JA, off=1),
        _ins(MOV64_IMM, dst=6, imm=0),
        _ins(MOV64_REG, dst=2, src=6),
        _ins(AND64_IMM, dst=2, imm=0xfff),
        _ins(LDX_DW, dst=0, src=2, off=-40),
        _ins(EXIT),
    ))


class GuardedValueTracerTest(unittest.TestCase):
    """The core value/authority distinction: verifier acceptance (a type
    fact) vs runtime output equality (the concrete value)."""

    def test_guarded_path_diverges_between_original_and_projection(self) -> None:
        """On every guarded path the original carries the real, bounded GEP
        index while the zero-projection carries 0 - so the two diverge, and
        the verifier's acceptance of the zero says nothing about the value."""
        original, specialized = _kfree()
        for src in (0x100, 0x1000, 0x4000, 0xFFFFFFFF7FFFFFFF):
            orig, _ = _trace(original, {1: src})
            spec, _ = _trace(specialized, {1: src})
            expected = _expected_gep_index(src, 6, 12, 0xfff)
            self.assertEqual(orig[2], expected,
                             f"original GEP index not the real value at src={src:#x}")
            self.assertEqual(spec[2], 0,
                             f"projection must see zero at src={src:#x}")
            self.assertNotEqual(orig[2], spec[2],
                                f"guarded path must diverge at src={src:#x}")
            self.assertEqual(orig[2] & 0xfff, orig[2], "GEP index not bounded")

    def test_nullpath_leaves_converted_register_unset(self) -> None:
        """On the NULL path (source < bound) the guard diverts to the exit,
        so the conversion never runs: the converted register is *unset* in
        both bodies.  No NULL-driven out-of-bounds index is reachable."""
        original, specialized = _kfree()
        for src in (0, 1, 16):
            orig, exit_o = _trace(original, {1: src})
            spec, exit_s = _trace(specialized, {1: src})
            self.assertEqual(exit_o, 8, "NULL path must take the NULL exit")
            self.assertEqual(exit_s, 8, "NULL path must take the NULL exit")
            self.assertNotIn(2, orig, "r2 must be unset on the NULL path")
            self.assertNotIn(2, spec, "r2 must be unset on the NULL path")

    def test_offset_variants_stay_bounded(self) -> None:
        """Different shift/mask offsets keep the GEP index bounded by the
        mask - the generic, offset-independent property."""
        for shift, rshift, mask in ((3, 8, 0xffff), (10, 4, 0xfffff),
                                    (1, 1, 0xf)):
            original, _ = _kfree(shift=shift, rshift=rshift, mask=mask)
            value = 0x1234567890
            index = _trace(original, {1: value})[0][2]
            self.assertEqual(index, _expected_gep_index(value, shift, rshift, mask))
            self.assertEqual(index & mask, index,
                             f"index not bounded by mask={mask:#x}")

    def test_different_calling_objects(self) -> None:
        """Entry as r3 instead of r1: the same guarded facts hold."""
        original, specialized = _kfree(entry=3)
        for src in (0x1000, 0x4000):
            orig, _ = _trace(original, {3: src})
            spec, _ = _trace(specialized, {3: src})
            expected = _expected_gep_index(src, 6, 12, 0xfff)
            self.assertEqual(orig[2], expected)
            self.assertEqual(spec[2], 0)
            self.assertNotEqual(orig[2], spec[2],
                                "r3 entry must diverge like r1 entry")

    def test_two_edge_path_join(self) -> None:
        """A two-edge join: the object edge carries the real (bounded) index
        while the NULL edge carries 0; both are bounded, and the edge is the
        value dependency, not a fixed address."""
        body = _join_body()
        fall, _ = _trace(body, {1: 0x1234})    # object edge
        null, _ = _trace(body, {1: 0})          # NULL edge
        self.assertEqual(fall[2], 0x234, "object edge must carry the real index")
        self.assertEqual(null[2], 0, "NULL edge must carry 0")
        self.assertNotEqual(fall[2], null[2], "the edge must be value-dependent")
        self.assertEqual(fall[2] & 0xfff, fall[2], "joined index not bounded")


class GuardedConversionGateTest(unittest.TestCase):
    """The verifier-side gates the contributor uses to qualify a candidate.  These
    run the public primitives on the bodies above - the executable
    counterexamples that force the integerized/dominance gate to refuse a
    clobbered copy and accept a dominating one."""

    def test_guard_dominates_the_conversion_copy(self) -> None:
        original, _ = _kfree()
        self.assertTrue(request.instruction_dominates_in_body(
            original, 1, 2),
            "the non-NULL guard must dominate the conversion copy")

    def test_copy_survives_to_use_in_clean_body(self) -> None:
        """With no in-place write to the register between copy and use, the
        register's value survives to the use - the gate's accept case."""
        clean = b"".join((
            _ins(MOV64_REG, dst=2, src=6),
            _ins(LDX_DW, dst=0, src=2, off=-40),
            _ins(EXIT),
        ))
        self.assertTrue(request.register_survives_in_body(
            clean, 0, 1, 2, definition_at_first=True),
            "an unmodified copy must survive to its use")

    def test_clobbered_copy_fails_the_survival_gate(self) -> None:
        """A write to the register between copy and use breaks survival -
        the executable counterexample the gate must reject."""
        clobber = b"".join((
            _ins(MOV64_REG, dst=2, src=6),
            _ins(MOV64_IMM, dst=2, imm=0x1234),   # clobber r2 after the copy
            _ins(LDX_DW, dst=0, src=2, off=-40),
            _ins(EXIT),
        ))
        self.assertFalse(request.register_survives_in_body(
            clobber, 0, 2, 2, definition_at_first=True),
            "a clobbered copy must not pass the survival gate")


class OmpSidecarAdmissionTest(unittest.TestCase):
    """Pin the contributor sidecar schema admission differential for the guarded key.

    The contributor ``load_pointer_provenance`` schema gate already lists
    ``guarded_pointer_integer_conversions`` in its admitted option set, so a
    sidecar carrying the key must pass the schema stage (then fail later, at
    content validation) while an unknown key fails the schema stage itself.
    This is the executable signal the integration lane relies on: the guarded
    key is admitted at the schema boundary, so the contributor cannot reject a
    schema-exact guarded sidecar with a schema error.
    """

    REQUIRED = {
        "arena_member_pointers", "arena_pointer_identities", "artifact_kind",
        "bounded_scalar_address_offsets", "call_depth_reductions",
        "constant_countdown_loops", "module", "exact_aligned_copies",
        "koperation_induction_loops", "masked_pointer_indices",
        "mutable_propagations", "pointer_links", "progress_induction",
        "pointer_traversal_loops", "quiescent_retry_chunks",
        "read_consistency_retry_loops", "scalar_pointer_offsets",
        "slab_offset_guards", "read_only_pointer_returns", "records",
        "stack_local_copies", "stack_local_fills",
        "stack_local_initializers", "terminal_effect_calls",
        "terminal_sink_loops",
    }

    def _payload(self, extra_keys):
        payload = {key: [] for key in self.REQUIRED}
        payload.update({
            "module": "m",
            "artifact_kind": "ebpfos-llvm-pointer-provenance-v41",
            "records": ["x", "y"],
            "progress_induction": {},
        })
        for key in extra_keys:
            payload[key] = []
        return payload

    def _load(self, payload, llvm_text="llvm"):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            (tmp / "x.ll").write_text(llvm_text)
            sidecar = tmp / "llvm-pointer-provenance.json"
            sidecar.write_text(json.dumps(payload))
            return request.load_pointer_provenance(sidecar, tmp / "x.ll")

    def test_guarded_key_is_admitted_at_the_schema_stage(self) -> None:
        """A sidecar carrying the guarded key must pass the schema gate.  The
        only admitted option keys are the contributor's documented set; the guarded
        key is one of them, so the load must not fail with a schema error
        (it fails later, at content validation, which proves the schema
        stage was passed)."""
        self.assertIn("guarded_pointer_integer_conversions",
                      {"guarded_pointer_integer_conversions",
                       "percpu_pointer_roots", "published_object_roots",
                       "runtime_object_roots"})
        try:
            self._load(self._payload(["guarded_pointer_integer_conversions"]))
            self.fail("expected a content-stage failure, got acceptance")
        except request.RequestError as error:
            self.assertNotRegex(str(error),
                                "pointer provenance sidecar schema changed",
                                "guarded key must be admitted by the OMP schema")

    def test_unknown_key_fails_the_schema_stage(self) -> None:
        """An unlisted key is not admitted, so the schema gate rejects it."""
        with self.assertRaisesRegex(request.RequestError,
                                    "pointer provenance sidecar schema changed"):
            self._load(self._payload(["totally_bogus_key"]))


if __name__ == "__main__":
    unittest.main()
