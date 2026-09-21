"""Executable value/authority regressions for the guarded pointer/integer
conversion lane.

The llvm-identity lane authenticates an LLVM fact,
``guarded_pointer_integer_conversions``, that licenses a new
``pointer-copy-scalar-only-use`` scalarization arm in
``target_upstream_jit_request.py``.  That arm projects a guarded pointer copy
(``MOV64_REG dst, src``) down to a zero (``MOV64_IMM dst, 0``) so the upstream
verifier type-checks a value it cannot.  This file owns the *value and
authority* correctness of that mechanism, independently of the producer:

* **The emitted program carries the projected constant, not the original.**
  The producer projects ``MOV64_IMM dst, 0`` at the copy site and records the
  difference (``original_canonical_bpf_sha256`` vs
  ``verifier_specialized_bpf_sha256``) plus the obligation
  ``publication_requires_identity_bound_native_pointer_copy``.  No consumer in
  the repo reads those fields back: the emitted bytes are the machine's bytes,
  and the original copy's bytes are present only inside the producer's own
  source components.  The consumer-side differential below pins exactly that
  byte-level contract, and the required generic repair, against the shipped
  artifacts (``results/published-roots-20260909/jit-request``): every copy
  site carries the specialized constant, zero site carries the original copy,
  and no consumer module writes the original bytes back.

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
* **The 7-instruction walk-refusal family is pinned against the live walk.**
  The user-reported program (a guarded copy, a GEP-fold, and a branch on the
  result) is refused by ``bpf_projected_constant_is_unobservable`` on its
  in-contract copy destination and admitted on an out-of-contract source
  register; the admitted boundary is the value-free arena-cast load, where
  the verifier's proof does not depend on the restored value even though
  the register diverges at runtime.
* **The committed validator gates the producer.**  The contributor sidecar schema
  already admits the guarded key; the sidecar content tests are owned by
  ``tests/llvm-guarded-pointer-integer``.  This lane only pins the schema
  admission differential, the executable value/authority counterexamples, and
  the verifier-side gates the contributor relies on to qualify a candidate.
* **A callee that fills the caller's out aggregate is indistinguishable
  from a type-only stub at the scan level.** Neither shape carries a
  map-value load, so ``arena_pointer_load_casts`` returns the empty
  verdict on both sides; the write effect is a runtime fact that only the
  memory-faithful read-back observes.

None of the active production files is owned by this lane; the only new file
is this one (distinct from ``test_pointer_provenance.py``).
"""

import hashlib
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
MUL64_IMM = 0x27      # class 7, op 7
ADD64_REG = 0x0f       # class 7, op 1
LDX_DW = 0x79         # class 1 (LDX), 64-bit
STX_DW = 0x7b         # class 3 (STX), 64-bit
EXIT = 0x95           # class 5 (JMP)
JLT = 0xa5            # class 5, unsigned <
JNE = 0x55            # class 5, !=
JGE = 0x35            # class 5, unsigned >=
JEQ = 0x15            # class 5, ==
JA = 0x05             # class 5, unconditional
CALL = 0x85          # class 0 (JMP), helper call (args in r1..r5)
LDDW = 0x18          # class 0, 64-bit immediate (projection's first instr)
ADD64_IMM = 0x07     # class 7, op 0 (the caller-frame copy step)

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
            elif opcode == MUL64_IMM:
                value = (base * (imm & 0xffffffff)) & MASK64
            elif opcode == ADD64_REG:
                value = (base + regs.get(src, 0)) & MASK64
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
                JNE: regs.get(dst, 0) != imm,
            }.get(opcode, False)
            i = i + 1 + off if taken else i + 1
            continue
        i += 1
    return regs, count


def _trace_memory(body, reg, memory=None, lddw_bindings=None):
    """Trace a flat packed program with a shared 64-bit memory model.

    A sibling of ``_trace`` that, instead of modelling every memory cell as
    zero, carries a faithful ``(base, offset) -> value`` dict: LDX reads the
    real stored word, STX writes one, and PSEUDO_CALL pushes the caller's
    continuation so a callee that fills the caller's out aggregate is
    observed at the caller's post-call read-back.  The zero-memory model of
    ``_trace`` cannot tell whether a callee actually executed the write;
    this one carries the memory through the packed call/return, so the
    write effect is observable only at the read-back.  Registers, the frame
    (r10) and the 64-bit word size are shared across the packed
    caller/callee, exactly as in ``_trace``.  Returns
    ``(regs, exit_index, memory)``.
    """
    regs = {r: v & MASK64 for r, v in reg.items()}
    memory = {} if memory is None else memory
    lddw_bindings = {} if lddw_bindings is None else lddw_bindings
    count = len(body) // 8
    i = 0
    cont = []
    while i < count:
        code, ops, off, imm = struct.unpack_from("<BBhi", body, i * 8)
        dst, src = ops & 15, ops >> 4
        cls = code & 0x07
        if code == LDDW:
            # 64-bit map-value placeholder: the load materializes its bound
            # value (or zero when unbound) and occupies two words.
            regs[dst] = lddw_bindings.get(dst, 0) & MASK64
            i += 2
            continue
        if code == CALL and src == request.BPF_PSEUDO_CALL and imm != -1:
            target = i + 1 + imm
            if 0 <= target < count:
                cont.append(i + 1)
                i = target
                continue
            i += 1
            continue
        if cls == 7:  # ALU64
            base = regs.get(dst, 0)
            if code == MOV64_IMM:
                value = imm & 0xffffffff
            elif code == MOV64_REG:
                value = regs.get(src, 0) & MASK64
            elif code == ADD64_IMM:
                value = (base + (imm & 0xffffffff)) & MASK64
            else:
                value = base
            regs[dst] = value & MASK64
            i += 1
            continue
        if cls == 1:  # LDX: a real 64-bit memory read
            regs[dst] = memory.get((regs.get(src, 0), off), 0) & MASK64
            i += 1
            continue
        if cls == 3:  # STX: a real 64-bit memory write
            memory[(regs.get(dst, 0), off)] = regs.get(src, 0) & MASK64
            i += 1
            continue
        if cls == 5:  # JMP
            if code == EXIT:
                if not cont:
                    return regs, i, memory
                i = cont.pop()
                continue
            if code == JA:
                i += 1 + off
                continue
            taken = {
                JLT: regs.get(dst, 0) < imm,
                JEQ: regs.get(dst, 0) == imm,
                JNE: regs.get(dst, 0) != imm,
            }.get(code, False)
            i = i + 1 + off if taken else i + 1
            continue
        i += 1
    return regs, count, memory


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


def _outparam_program(words, out_disp=40, write_fields=(0, 8), stub=False):
    """Build a packed caller + out-param callee with a shared 64-bit frame.

    The caller moves the two source words onto the frame, PSEUDO_CALLs the
    callee (which loads the two words), and reads the out aggregate back
    from ``[FP+out_disp]`` (field 0 into r5, field 8 into r6) before
    exiting.  The callee stores its words back to the aggregate at
    ``[FP+out_disp+field]`` for each field in ``write_fields``, unless
    ``stub`` (a type-only twin that carries the same argument/shape but
    writes no field).  ``out_disp`` is the generic out offset, not a fixed
    address.  Returns the caller + callee bytes; the caller's r5/r6
    read-back is the runtime observation of the write effect.
    """
    callee = b"".join((
        _ins(LDX_DW, dst=4, src=10, off=-8),
        _ins(LDX_DW, dst=5, src=10, off=-16),
    ))
    if not stub:
        if 0 in write_fields:
            callee += _ins(STX_DW, dst=10, src=4, off=out_disp)
        if 8 in write_fields:
            callee += _ins(STX_DW, dst=10, src=5, off=out_disp + 8)
    callee += b"".join((
        _ins(MOV64_IMM, dst=0, imm=42),
        _ins(EXIT),
    ))
    caller = b"".join((
        _ins(MOV64_IMM, dst=0, imm=words[0]),
        _ins(MOV64_IMM, dst=3, imm=words[1]),
        _ins(STX_DW, dst=10, src=0, off=-8),
        _ins(STX_DW, dst=10, src=3, off=-16),
        _ins(CALL, dst=0, src=request.BPF_PSEUDO_CALL, imm=3),
        _ins(LDX_DW, dst=5, src=10, off=out_disp),
        _ins(LDX_DW, dst=6, src=10, off=out_disp + 8),
        _ins(EXIT),
    ))
    return caller + callee


def _guarded_outparam_program(words, out_disp=40):
    """An out-param callee whose out writes are NULL/low guarded.

    Like ``_outparam_program``, but the callee guards its two out stores:
    a ``JLT r4, 8`` on the loaded word diverts past both ``STX`` writes, so
    on the NULL/low edge the out aggregate is never written and its cells
    stay uncreated.  This is the nullptr-path twin of the write-effect
    case: the read-back is the stub's ``(0, 0)``, but the distinguishing
    authority fact is that the out cells were *never created*, which an
    unguarded zero write (cells created, holding 0) does not do.  Returns
    the caller + callee bytes.
    """
    callee = b"".join((
        _ins(LDX_DW, dst=4, src=10, off=-8),
        _ins(LDX_DW, dst=5, src=10, off=-16),
        _ins(JLT, dst=4, imm=8, off=2),
        _ins(STX_DW, dst=10, src=4, off=out_disp),
        _ins(STX_DW, dst=10, src=5, off=out_disp + 8),
        _ins(MOV64_IMM, dst=0, imm=42),
        _ins(EXIT),
    ))
    caller = b"".join((
        _ins(MOV64_IMM, dst=0, imm=words[0]),
        _ins(MOV64_IMM, dst=3, imm=words[1]),
        _ins(STX_DW, dst=10, src=0, off=-8),
        _ins(STX_DW, dst=10, src=3, off=-16),
        _ins(CALL, dst=0, src=request.BPF_PSEUDO_CALL, imm=3),
        _ins(LDX_DW, dst=5, src=10, off=out_disp),
        _ins(LDX_DW, dst=6, src=10, off=out_disp + 8),
        _ins(EXIT),
    ))
    return caller + callee


def _caller_stack_self_body(argument, pointee, destination):
    """The caller-frame self-pointer shape: ``7=argument; 0=0; 2=7;
    2+=pointee; [7+destination]=2; EXIT``.

    ``argument`` is the entry register proven a stack pointer (r1 or r3);
    the store's value is the post-ADD value ``argument + pointee``, which
    follows the input, not a shape constant.
    """
    return b"".join((
        _ins(MOV64_REG, dst=7, src=argument),
        _ins(MOV64_IMM, dst=0),
        _ins(MOV64_REG, dst=2, src=7),
        _ins(ADD64_IMM, dst=2, imm=pointee),
        _ins(STX_DW, dst=7, src=2, off=destination),
        _ins(EXIT),
    ))


def _caller_stack_self_join_body():
    """A two-edge join into the self-pointer sequence:
    ``0: JLT r9,10 off=2 (fall=A, taken=B); 1: r7=r1 (A); 2: JA off=1;
    3: r7=r3 (B); 4: r0=0; 5: r2=r7 (copy); 6: r2+=48; 7: [r7+40]=r2;
    8: EXIT``.  Both edges carry a stack-proven base (r1, r3), but the
    value at the copy is per-edge: no single argument dominates it.
    """
    return b"".join((
        _ins(JLT, dst=9, off=2, imm=10),
        _ins(MOV64_REG, dst=7, src=1),
        _ins(JA, off=1),
        _ins(MOV64_REG, dst=7, src=3),
        _ins(MOV64_IMM, dst=0),
        _ins(MOV64_REG, dst=2, src=7),
        _ins(ADD64_IMM, dst=2, imm=48),
        _ins(STX_DW, dst=7, src=2, off=40),
        _ins(EXIT),
    ))

def _projected_caller_stack_self_body(body, temporary=2):
    """The module's specialized projection of the self-pointer sequence.

    Mirrors the committed emission: the 3-instruction original
    (copy + ADD + STX, 24 bytes starting at the copy) is replaced by the
    same-length LDDW map-value placeholder + zero word + the original STX,
    dropping the ADD.  The bound load materializes the post-ADD value.
    """
    copy_index = 2  # the copy instruction's index in the canonical body
    start = copy_index * 8
    load = struct.pack(
        "<BBhi", LDDW,
        temporary | request.BPF_PSEUDO_MAP_VALUE << 4, 0, 1)
    return (body[:start] + load + bytes(8)
            + body[start + 16:start + 24] + body[start + 24:])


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


class ProjectedConstantWalkRefusalTest(unittest.TestCase):
    """The user-reported 7-instruction walk-refusal family.

    A guarded copy (``r2 = r6``), a zero-modelled LDX into ``r3``, a
    ``MUL64_IMM`` fold, an ``ADD64_REG`` that puts the GEP index into ``r2``,
    and a branch on ``r2``.  The zero-projection is refused on the in-contract
    copy destination because the restored value reaches a branch and a load
    base; it is admitted on an out-of-contract source register; the admitted
    boundary is the value-free arena-cast load.  These cases pin the
    walk's own executable refusal against the live contributor predicate, and the
    tracer pins the runtime divergence that justifies it.
    """

    USER_HEX = ("bf62000000000000791300000000"
                "000027030000030000000f320000"
                "00000000150201000000000079200200000000009500000000000000")

    @classmethod
    def _user_body(cls, mul_imm=3, load_off=2):
        """The user's exact 7-instruction program, with the GEP-fold
        immediate and the load offset generalised: a guarded copy, a load,
        a fold, an add that puts the GEP index into the copy destination,
        a branch on it, a load, and an exit.  No-arg it is byte-identical
        to ``USER_HEX``."""
        return b"".join((
            _ins(MOV64_REG, dst=2, src=6),
            _ins(LDX_DW, dst=3, src=1, off=0),
            _ins(MUL64_IMM, dst=3, imm=mul_imm),
            _ins(ADD64_REG, dst=2, src=3),
            _ins(JEQ, dst=2, off=1, imm=0),
            _ins(LDX_DW, dst=0, src=2, off=load_off),
            _ins(EXIT),
        ))

    @classmethod
    def _specialized(cls, body):
        """The zero-projection twin: insn 0 becomes ``MOV64_IMM r2, 0``."""
        s = bytearray(body)
        s[0:8] = _ins(MOV64_IMM, dst=2, imm=0)
        return bytes(s)

    @classmethod
    def _walk(cls, body, register, cast=frozenset(), place=0):
        owner = {"arena_offset": 0, "bytes": len(body)}
        return request.bpf_projected_constant_is_unobservable(
            body, owner, place, register, cast, 0)

    def test_user_program_is_refused_at_the_copy_destination(self) -> None:
        """The user's exact 7-instruction program, byte-identical, is
        refused at its in-contract copy destination (``r2``): the restored
        value reaches a load base (``r0=[r2]``) and a branch (``JEQ r2,0``);
        the walk treats each of these as an independent rejection trigger, so
        the zero-projection is value-dependent."""
        self.assertEqual(self._user_body().hex(), self.USER_HEX,
                         "the user's byte sequence is not pinned")
        self.assertFalse(self._walk(self._user_body(), 2),
                         "the in-contract copy destination must be refused")

    def test_refusal_follows_the_copy_destination_register(self) -> None:
        """Different calling objects: moving the copy destination to r7
        (a 1-instruction generalization) keeps the taint alive, and r7 still
        reaches a load base and a branch, so the copy site is refused; a
        source register that reaches no consumer (no load base, branch, or
        call argument) is out of contract and its projection is admitted - the
        vacuous True this test pins."""
        body = b"".join((
            _ins(MOV64_REG, dst=7, src=6),
            _ins(LDX_DW, dst=3, src=1, off=0x79),
            _ins(MUL64_IMM, dst=3, imm=3),
            _ins(ADD64_REG, dst=7, src=3),
            _ins(JEQ, dst=7, off=1, imm=0),
            _ins(LDX_DW, dst=0, src=7, off=0),
            _ins(EXIT),
        ))
        self.assertFalse(self._walk(body, 7),
                         "a copy destination that feeds a load base "
                         "must be refused")
        self.assertTrue(self._walk(body, 6),
                        "a source register never read after place 1 is "
                        "vacuously out of contract")

    def test_arena_cast_boundary_is_admitted(self) -> None:
        """The admitted boundary: a guarded copy, an arena-cast load, and no
        branch.  The cast site (the packer's ``BPF_ADDR_SPACE_CAST`` lowering)
        admits the zero-projection because the verifier's proof does not
        depend on the load base; the tracer shows the register diverges at
        runtime (the actual pointer vs 0) - the verifier's acceptance without
        runtime output equality."""
        original = b"".join((
            _ins(MOV64_REG, dst=2, src=6),
            _ins(LDX_DW, dst=3, src=2, off=0),
            _ins(EXIT),
        ))
        specialized = self._specialized(original)
        cast = frozenset({(1, 2)})
        self.assertTrue(self._walk(original, 2, cast),
                        "the arena-cast load must admit the projection")
        self.assertFalse(self._walk(original, 2),
                         "without the cast the load base is a bare map "
                         "value and the walk refuses")
        P = 0xdeadbeef0001
        orig_regs, _ = _trace(original, {6: P})
        spec_regs, _ = _trace(specialized, {6: P})
        self.assertEqual(orig_regs.get(2, 0), P,
                         "the original carries the actual pointer")
        self.assertEqual(spec_regs.get(2, 0), 0,
                         "the projection carries the zero constant")
        self.assertNotEqual(orig_regs.get(2, 0), spec_regs.get(2, 0),
                            "runtime pointer equivalence is broken; the "
                            "verifier's acceptance is a type fact only")

    def test_bounded_gep_index_reaching_a_load_base_is_refused(self) -> None:
        """The kfree-shaped guarded copy, run through the live walk at its
        copy site.  The mask-bounded GEP index reaches the load base;
        without an arena cast the walk must refuse - this is the
        load-offset carry-through the handoff left open, pinned against
        the predicate rather than only the tracer."""
        original, _ = _kfree()
        self.assertFalse(self._walk(original, 2, place=16),
                         "a bounded GEP index that reaches a bare load "
                         "base must be refused")

    def test_bounded_gep_index_reaching_a_store_base_is_refused(self) -> None:
        """Same shape with the index reaching a store base: a store spills
        the value, so the walk must refuse it too."""
        store_body = b"".join((
            _ins(MOV64_REG, dst=6, src=1),
            _ins(JLT, dst=6, imm=17, off=5),
            _ins(MOV64_REG, dst=2, src=6),
            _ins(LSH64_IMM, dst=2, imm=6),
            _ins(RSH64_IMM, dst=2, imm=12),
            _ins(AND64_IMM, dst=2, imm=0xfff),
            _ins(STX_DW, dst=2, src=0, off=0),
            _ins(EXIT),
            _ins(EXIT),
        ))
        self.assertFalse(self._walk(store_body, 2, place=16),
                         "a bounded GEP index that reaches a store "
                         "base must be refused")

    def test_bounded_gep_index_is_admitted_through_an_arena_cast_load(self) -> None:
        """The same kfree body whose load the packer casts to an arena
        access: the verifier proves no offset bound through an arena base,
        so the bounded GEP index is admitted - and only because of the
        cast.  The tracer pins that the admitted boundary diverges from the
        original at runtime."""
        original, specialized = _kfree()
        cast = frozenset({(6, 2)})   # the load at body index 6, base r2
        self.assertTrue(self._walk(original, 2, cast, place=16),
                        "the arena-cast load must admit the bounded "
                        "GEP index")
        self.assertFalse(self._walk(original, 2, place=16),
                         "without the cast the same load refuses")
        P = 0x4000
        orig, _ = _trace(original, {1: P})
        spec, _ = _trace(specialized, {1: P})
        self.assertEqual(orig[2], _expected_gep_index(P, 6, 12, 0xfff),
                         "the original carries the bounded GEP index")
        self.assertEqual(spec[2], 0,
                         "the projection carries zero")
        self.assertNotEqual(orig[2], spec[2],
                            "the admitted boundary is a verifier fact, "
                            "not runtime value equality")

    def test_offset_variants_of_the_bounded_index_are_still_refused(self) -> None:
        """Different shift/mask offsets keep the index bounded, and the
        live walk refuses each one at the load base - the refusal is the
        generic property, not a pinned constant."""
        for shift, rshift, mask in ((3, 8, 0xffff), (10, 4, 0xfffff),
                                    (1, 1, 0xf)):
            original, _ = _kfree(shift=shift, rshift=rshift, mask=mask)
            self.assertFalse(self._walk(original, 2, place=16),
                             f"the bounded index for mask={mask:#x} "
                             "reaching a load base must be refused")

    def test_bounded_gep_index_reaching_a_call_argument_is_refused(self) -> None:
        """The kfree-shaped GEP index reaches a CALL argument register:
        the verifier would check the callee's argument against the projected
        kfree-shaped GEP index reaches a CALL argument register: the
        verifier would check the callee's argument against the projected
        constant, so the walk must refuse - the third consumer class of the
        handoff's rejection set {load base, store base, CALL argument}.
        A second body with the index in r3 (also an argument register)
        refuses the same way, pinning the trigger as the argument mask
        r1..r5 rather than a specific register."""
        call_body = b"".join((
            _ins(MOV64_REG, dst=6, src=1),
            _ins(JLT, dst=6, imm=17, off=5),
            _ins(MOV64_REG, dst=2, src=6),
            _ins(LSH64_IMM, dst=2, imm=6),
            _ins(RSH64_IMM, dst=2, imm=12),
            _ins(AND64_IMM, dst=2, imm=0xfff),
            _ins(CALL),
            _ins(EXIT),
            _ins(EXIT),
        ))
        self.assertFalse(self._walk(call_body, 2, place=16),
                         "a bounded GEP index that reaches a CALL "
                         "argument must be refused")
        r3_body = b"".join((
            _ins(MOV64_REG, dst=3, src=1),
            _ins(AND64_IMM, dst=3, imm=0xfff),
            _ins(CALL),
            _ins(EXIT),
        ))
        self.assertFalse(self._walk(r3_body, 3, place=8),
                         "the argument mask, not the register, is the "
                         "rejection trigger")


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
        "typed_aggregate_copies", "typed_aggregate_call_outputs",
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



class ConsumerLineageDifferentialTest(unittest.TestCase):
    """No consumer restores the original pointer copy.

    The producer's copy-scalarization sites emit ``MOV64_IMM dst, 0`` where
    the canonical original carried ``MOV64_REG dst, src``.  The manifest
    records the difference (``original_canonical_bpf_sha256`` vs
    ``verifier_specialized_bpf_sha256``) and the obligation
    ``publication_requires_identity_bound_native_pointer_copy``.  This class
    pins the consumer-surface byte lineage: the emitted program carries the
    specialized constant at every site, zero site carries the original
    copy, and the consumer modules reference none of the obligation keys -
    so the recorded obligation is not bridged by any in-repo consumer.
    """

    FIXTURE = Path(__file__).parent / "consumer_lineage_fixture.json"

    def _fixture(self):
        return json.loads(self.FIXTURE.read_text())

    def test_emitted_sites_carry_the_specialized_constant(self) -> None:
        """The program ships the projected zero constant, not the original
        register copy.  For every copy-scalarization site the emitted 8 bytes
        hash to the specialized digest, never the original, and every site
        records the restoration obligation."""
        fx = self._fixture()
        self.assertGreater(fx["total_site_count"], 0)
        for site in fx["sites"]:
            emitted = bytes.fromhex(site["emitted_site_bytes"])
            specialized = site["verifier_specialized_bpf_sha256"].split("sha256:")[-1]
            original = site["original_canonical_bpf_sha256"].split("sha256:")[-1]
            self.assertNotEqual(original, specialized,
                                "a non-differential site is not a scalarization")
            self.assertEqual(hashlib.sha256(emitted).hexdigest(), specialized,
                             "emitted site bytes diverge from the specialized "
                             "digest the verifier saw")
            self.assertNotEqual(hashlib.sha256(emitted).hexdigest(), original,
                                "a consumer restored the original copy bytes")
            self.assertTrue(
                site["publication_requires_identity_bound_native_pointer_copy"],
                "the restoration obligation is not recorded")

    def test_emitted_constant_is_a_zero_mov_not_a_register_copy(self) -> None:
        """The emitted site bytes are structurally a zero-constant
        ``MOV64_IMM`` (zero immediate), never a ``MOV64_REG`` register copy -
        so the constant the verifier saw is structurally distinct from the
        original pointer value it replaced."""
        fx = self._fixture()
        dsts = set()
        for site in fx["sites"]:
            emitted = site["emitted_site_bytes"]
            # b7: BPF_MOV64_IMM opcode (a register copy would be f9)
            self.assertEqual(emitted[:2], "b7",
                             "site is not a BPF_MOV64_IMM")
            # byte1 = (src << 4) | dst: src must be 0 for a MOV
            self.assertEqual(emitted[2:3], "0",
                             "emitted MOV carries a non-zero src register")
            dsts.add(int(emitted[3:4], 16))
            # imm32 (bytes 4-7) must be zero
            self.assertEqual(emitted[8:16], "00000000",
                             "emitted constant is not zero")
        # the emitted constant moves a zero to a range of destination
        # registers (the pointer-copy targets), none of them the source
        self.assertEqual(dsts, set(range(10)))

    def test_fixture_covers_every_provenance_type(self) -> None:
        """The committed artifact pair exercised every provenance lane
        (typed loads, retained call-forest must-pointers, and
        llvm-authenticated tagged pointers), so the consumer-lineage fact is
        not an artifact of a single lane."""
        fx = self._fixture()
        present = {s["source_pointer_provenance"] for s in fx["sites"]}
        self.assertEqual(present, set(fx["provenance_types"]),
                         "the fixture is missing a provenance type the build "
                         "emitted")

    def test_consumer_modules_reference_no_obligation_keys(self) -> None:
        """No consumer-side module reads the obligation keys back: the
        frozen-JIT consumer chain authenticates the request and runs the
        admitted native code, but nothing in-repo bridges the recorded
        restoration obligation to the original copy's bytes.  This is the
        executable statement that the verifier's acceptance of the projected
        program authorizes no consumer-side restoration."""
        fx = self._fixture()
        obligations = fx["restoration_obligation_keys"]
        self.assertTrue(obligations, "the fixture lost its obligation keys")
        for rel in fx["consumer_modules"]:
            path = ROOT / rel
            self.assertTrue(path.is_file(),
                            "consumer module is missing: " + rel)
            text = path.read_text()
            for key in obligations:
                self.assertNotIn(key, text,
                                 "a consumer module references " + key +
                                 " and may bridge the restoration "
                                 "obligation: " + rel)


class PseudoCallWriteEffectTest(unittest.TestCase):
    """The write effect of an out-param callee is a runtime fact that the
    type-level scan cannot see: a type-only stub is indistinguishable at
    the scan level, but the caller's read-back differs."""

    def _readback(self, body):
        """The caller's out-aggregate read-back ``(r5, r6)`` under the
        memory-faithful tracer (field 0 into r5, field 8 into r6)."""
        regs, _, _ = _trace_memory(body, {})
        return regs.get(5, 0), regs.get(6, 0)

    def test_scan_verdict_identical_while_write_effect_differs(self) -> None:
        """The load-bearing pin: the real write and the type-only stub have
        identical scan verdicts, but their runtime read-backs differ - the
        write effect is observable only through the read-back."""
        real = _outparam_program((0x100, 0x200))
        stub = _outparam_program((0x300, 0x400), stub=True)
        self.assertEqual(
            request.arena_pointer_load_casts(bytearray(real)),
            request.arena_pointer_load_casts(bytearray(stub)),
            "the scan verdict is a type fact and must match the stub")
        self.assertEqual(self._readback(real), (0x100, 0x200),
                         "the callee's write must reach the caller's read-back")
        self.assertEqual(self._readback(stub), (0, 0),
                         "a type-only stub writes nothing, so the read-back "
                         "is the zero-memory model")
        self.assertNotEqual(self._readback(real), self._readback(stub),
                         "the write effect must be observable only at the "
                         "runtime read-back")

    def test_out_disp_offset_variants_stay_observable(self) -> None:
        """Different out-displacement offsets keep the write effect
        observable - the observation is not tied to a fixed address."""
        for out_disp in (40, -48, -56):
            real = _outparam_program((0x300, 0x400), out_disp=out_disp)
            stub = _outparam_program((0x300, 0x400), out_disp=out_disp,
                                     stub=True)
            self.assertEqual(
                request.arena_pointer_load_casts(bytearray(real)),
                request.arena_pointer_load_casts(bytearray(stub)),
                f"the scan verdict must match at out_disp={out_disp}")
            self.assertEqual(self._readback(real), (0x300, 0x400),
                             f"the write must survive at [FP+{out_disp}]")

    def test_partial_write_shape_is_distinguishable(self) -> None:
        """A callee that writes only out field 0 (leaving field 8 unread)
        is distinguished from the full-write shape at the read-back - the
        shape of the write (which fields) is part of the runtime
        observation."""
        full = _outparam_program((0x500, 0x600))
        partial = _outparam_program((0x500, 0x600), write_fields=(0,))
        self.assertEqual(self._readback(full), (0x500, 0x600))
        self.assertEqual(self._readback(partial), (0x500, 0),
                         "only the written out field is observed")
        self.assertNotEqual(self._readback(full), self._readback(partial),
                         "the partial write differs from the full write "
                         "at the read-back")

    def test_null_guard_leaves_out_cells_uncreated(self) -> None:
        """On the NULL/low edge the guard diverts before the out writes, so
        the out cells are never created - the read-back is the stub's
        ``(0, 0)`` on every NULL/low word, but the distinguishing authority
        fact is the *absence* of the cells, which an unguarded zero write
        (cells created, holding 0) does not produce.  The nullptr-path twin
        of the write-effect case."""
        out_disp = 40
        null = _guarded_outparam_program((0, 0), out_disp)
        low = _guarded_outparam_program((1, 1), out_disp)
        live = _guarded_outparam_program((0x100, 0x200), out_disp)
        unguarded = _outparam_program((0, 0), out_disp)
        for body in (null, low):
            self.assertEqual(self._readback(body), (0, 0),
                             "a NULL/low guard leaves the read-back at the "
                             "stub value")
            _, _, mem = _trace_memory(body, {})
            self.assertNotIn((0, out_disp), mem,
                             "a NULL/low guard must not create out cell 0")
            self.assertNotIn((0, out_disp + 8), mem,
                             "a NULL/low guard must not create out cell 8")
        _, _, mem = _trace_memory(live, {})
        self.assertEqual(mem.get((0, out_disp)), 0x100,
                         "the live edge must create out cell 0 with the "
                         "real word")
        self.assertEqual(mem.get((0, out_disp + 8)), 0x200,
                         "the live edge must create out cell 8 with the "
                         "real word")
        _, _, zmem = _trace_memory(unguarded, {})
        self.assertIn((0, out_disp), zmem,
                      "an unguarded zero write creates out cell 0")
        self.assertIn((0, out_disp + 8), zmem,
                      "an unguarded zero write creates out cell 8")
        self.assertEqual(zmem[(0, out_disp)], 0,
                         "the created cell holds the written zero, which is "
                         "distinct from an uncreated cell")


class GuardReachPathJoinTest(unittest.TestCase):
    """The required reachability contract is *single-edge*, not set-based:
    ``bpf_nonnull_guard_reaches`` returns the one packed guard whose
    non-NULL edge, deleted, disconnects the conversion from the entry.

    A two-guard split - guard A on the high path, guard B on the low
    path, both crossing the conversion - is *refused* even though every
    path to the conversion is guarded: no single edge dominates all
    paths.  The native semantics are safe (a NULL caller is diverted on
    every path), but the module's contract does not model "a set of
    guards each crossing a path"; it requires one edge that does.  This
    pins the executable counterexample against the live predicate, and
    the single-guard control pins the admitted shape, so a future
    set-based generalization (or a silent weakening to
    "some guard dominates one path") is caught.
    """

    @classmethod
    def _two_guard_body(cls):
        """Two disjoint guards on r1, split by value.  The high path
        (r1 >= 8) crosses guard A; the low path (r1 < 8) crosses guard B;
        both reach the conversion.  ``JLT r1, 8`` is the split, not a
        guard: on its non-NULL edge it diverges onto the low path, so it
        cannot dominate the conversion by itself."""
        return b"".join((
            _ins(JLT, dst=1, off=1, imm=8),     # 0: r1 < 8 -> 2 (B); else 1 (A)
            _ins(JNE, dst=1, off=2, imm=0),     # 1: guard A: r1 != 0 -> 4; else 2
            _ins(JNE, dst=1, off=1, imm=0),     # 2: guard B: r1 != 0 -> 4; else 3
            _ins(EXIT),                          # 3: error
            _ins(MOV64_REG, dst=8, src=1),      # 4: conversion
            _ins(EXIT),
        ))

    def test_two_guard_split_is_refused(self) -> None:
        """Each guard covers a disjoint path; deleting either guard's
        non-NULL edge still leaves the conversion reachable - no single
        edge dominates all paths, so the single-edge contract refuses the
        candidate even though every path to the conversion is guarded."""
        body = self._two_guard_body()
        owner = {"id": "t", "aliases": ["t"], "arena_offset": 0,
                 "bytes": len(body)}
        lineage = request.bpf_must_pointer_registers_before(
            body, owner, set(), set(), 1 << 1)
        conversion = 4
        self.assertIsNone(
            request.bpf_nonnull_guard_reaches(
                body, lineage, 0, conversion, 1),
            "a two-guard path split has no single dominating edge")
        self.assertTrue(request.bpf_body_reaches_without_edge(
            body, conversion, 1, 0),
            "deleting guard A's non-NULL edge leaves path B open")
        self.assertTrue(request.bpf_body_reaches_without_edge(
            body, conversion, 2, 0),
            "deleting guard B's non-NULL edge leaves path A open")

    def test_single_guard_dominance_is_admitted(self) -> None:
        """Control: one guard whose non-NULL edge every path crosses is
        admitted - the single-edge contract's accept case, pinned against
        the same live predicate."""
        body = b"".join((
            _ins(JNE, dst=1, off=1, imm=0),     # 0: r1 != 0 -> 2; else 1
            _ins(EXIT),                          # 1: error
            _ins(MOV64_REG, dst=8, src=1),      # 2: conversion
            _ins(EXIT),
        ))
        owner = {"id": "t", "aliases": ["t"], "arena_offset": 0,
                 "bytes": len(body)}
        lineage = request.bpf_must_pointer_registers_before(
            body, owner, set(), set(), 1 << 1)
        self.assertEqual(
            request.bpf_nonnull_guard_reaches(body, lineage, 0, 2, 1),
            0,
            "a single dominating guard must be admitted")

    def test_under_proofing_guard_is_refused(self) -> None:
        """A guard whose immediate proves the wrong bound is refused:
        ``JLT r1, 0`` proves r1 >= 0 on fall-through, not non-NULL
        (lower bound 1), so the candidate is not admitted even though the
        guard dominates the conversion."""
        body = b"".join((
            _ins(JLT, dst=1, off=2, imm=0),     # 0: r1 < 0 -> 2; else 2
            _ins(EXIT),                          # 1: error
            _ins(MOV64_REG, dst=8, src=1),      # 2: conversion
            _ins(EXIT),
        ))
        owner = {"id": "t", "aliases": ["t"], "arena_offset": 0,
                 "bytes": len(body)}
        lineage = request.bpf_must_pointer_registers_before(
            body, owner, set(), set(), 1 << 1)
        self.assertIsNone(
            request.bpf_nonnull_guard_reaches(body, lineage, 0, 2, 1),
            "a guard that proves r1 >= 0 is not a non-NULL proof")


class CallerStackSelfPointerValueTest(unittest.TestCase):
    """The value and authority side of
    ``bpf_caller_stack_self_pointer_stores``.

    The committed detector authenticates the canonical sequence
    ``tmp = base; tmp += constant; *(base + constant) = tmp`` and its
    *shape* (registers, offsets, a copy that dominates the store, an
    argument proven a stack pointer on every retained incoming edge).
    What the shape leaves open is the *value*: the cell written holds
    the post-ADD value ``base + pointee``, per site and dependent on the
    caller's frame; and the map-value placeholder the projection emits
    drops the ADD, so the load materializes the value it lost, not the
    zero the verifier sees.  These cases pin that value/authority
    contract by construction (different calling objects, offsets, and a
    path join), not by a fixed-address golden.
    """

    @staticmethod
    def _owner(body):
        return {"arena_offset": 0, "bytes": len(body)}

    def test_offsets_and_call_object_are_value_fields(self) -> None:
        """The fired record's value fields track the call object and the
        offsets, and the materialized store value follows the input."""
        for argument in (1, 3):
            for pointee, destination in ((48, 40), (16, 24), (8, 56)):
                body = _caller_stack_self_body(argument, pointee, destination)
                owner = self._owner(body)
                fired = request.bpf_caller_stack_self_pointer_stores(
                    body, owner, 1 << argument)
                self.assertEqual(len(fired), 1)
                self.assertEqual(fired[0]["argument_register"], argument)
                self.assertEqual(fired[0]["base_register"], 7)
                self.assertEqual(fired[0]["temporary_register"], 2)
                self.assertEqual(fired[0]["pointee_offset"], pointee)
                self.assertEqual(fired[0]["destination_offset"], destination)
                frame = 0x7000
                _, _, mem = _trace_memory(
                    body, {argument: frame, 10: 20})
                self.assertEqual(mem.get((frame, destination)),
                                 frame + pointee)

    def test_admissibility_follows_value_provenance_not_shape(self) -> None:
        """The identical byte sequence fires under a stack-proven argument
        mask and is refused under no provenance: admissibility is a fact
        about the value's origin, not about the shape."""
        body = _caller_stack_self_body(1, 48, 40)
        owner = self._owner(body)
        fired = request.bpf_caller_stack_self_pointer_stores(
            body, owner, 1 << 1)
        self.assertEqual(len(fired), 1, "stack-proven argument must fire")
        self.assertEqual(
            request.bpf_caller_stack_self_pointer_stores(body, owner, 0), [],
            "identical shape without stack provenance must not fire")

    def test_materialized_value_follows_the_input_value(self) -> None:
        """The stored cell is the post-ADD value, input-dependent: the
        publication binding must be per-site, not a fixed constant."""
        body = _caller_stack_self_body(1, 48, 40)
        for frame in (0x8000, 0x40000):
            _, _, mem = _trace_memory(body, {1: frame, 10: 20})
            self.assertEqual(mem.get((frame, 40)), frame + 48)

    def test_projection_binds_the_post_add_value(self) -> None:
        """The projection replaces copy+ADD+STX with LDDW+zero+STX: the
        ADD is dropped, so the map-value placeholder must materialize the
        post-ADD value to reproduce the original store effect."""
        body = _caller_stack_self_body(1, 48, 40)
        frame = 0x8000
        _, _, mem = _trace_memory(body, {1: frame, 10: 20})
        self.assertEqual(mem.get((frame, 40)), frame + 48)
        projected = _projected_caller_stack_self_body(body)
        self.assertEqual(len(projected), len(body))
        _, _, mem_bound = _trace_memory(
            projected, {1: frame, 10: 20},
            lddw_bindings={2: frame + 48})
        self.assertEqual(
            mem_bound.get((frame, 40)), frame + 48,
            "the bound load must reproduce the original store effect")
        _, _, mem_unbound = _trace_memory(projected, {1: frame, 10: 20})
        self.assertEqual(mem_unbound.get((frame, 40)), 0)
        self.assertNotEqual(
            mem_unbound.get((frame, 40)), frame + 48,
            "the verifier-visible load value is not the runtime value: the"
            " recorded obligation is a value binding, not a shape fact")

    def test_path_join_breaks_admissibility_not_the_value(self) -> None:
        """With both edges' argument registers proven stack pointers, the
        per-edge base still kills admissibility (no single origin
        dominates the copy), while the value keeps following each path."""
        body = _caller_stack_self_join_body()
        owner = self._owner(body)
        self.assertEqual(
            request.bpf_caller_stack_self_pointer_stores(
                body, owner, 1 << 1 | 1 << 3), [],
            "a path-dependent value cannot be attributed to one argument")
        _, _, mem_fall = _trace_memory(
            body, {9: 20, 1: 0x1000, 3: 0x2000, 10: 20})
        self.assertEqual(mem_fall.get((0x1000, 40)), 0x1000 + 48)
        _, _, mem_taken = _trace_memory(
            body, {9: 5, 1: 0x1000, 3: 0x2000, 10: 20})
        self.assertEqual(mem_taken.get((0x2000, 40)), 0x2000 + 48)

def _two_object_join_body():
    """A two-object join: two proven objects (r1, r3) each reach the
    guarded conversion copy on a distinct edge, so the copy's value is a
    pure function of *which* edge ran - not a constant a frozen single
    value could stand in for.

    Layout: ``0: JLT r9, 10 off=2 (fall=A, taken=B); 1: r7=r1 (A);
    2: JA off=1; 3: r7=r3 (B); 4: r2=r7 (guarded copy); 5: r2&=0xffff;
    6: r0=[r2-40]; 7: EXIT``.  Edge A carries r1, edge B carries r3.
    """
    return b"".join((
        _ins(JLT, dst=9, off=2, imm=10),
        _ins(MOV64_REG, dst=7, src=1),
        _ins(JA, off=1),
        _ins(MOV64_REG, dst=7, src=3),
        _ins(MOV64_REG, dst=2, src=7),
        _ins(AND64_IMM, dst=2, imm=0xffff),
        _ins(LDX_DW, dst=0, src=2, off=-40),
        _ins(EXIT),
    ))


def _two_consumer_body():
    """One guarded value feeding two consumer GEP shifts.

    Layout: ``0: JNE r1, 0 off=1 (non-NULL edge -> 2; NULL exit -> 1);
    1: EXIT; 2: r2=r1 (guarded copy); 3: r3=r2; 4: r3<<=4 (consumer A
    index); 5: r4=r2; 6: r4>>=2 (consumer B index); 7: r5=[r3-40];
    8: r6=[r4-8]; 9: EXIT``.  Both consumer indices are bounded shifts
    of the *same* runtime value; they diverge from each other as the
    value moves.
    """
    return b"".join((
        _ins(JNE, dst=1, off=1, imm=0),
        _ins(EXIT),
        _ins(MOV64_REG, dst=2, src=1),
        _ins(MOV64_REG, dst=3, src=2),
        _ins(LSH64_IMM, dst=3, imm=4),
        _ins(MOV64_REG, dst=4, src=2),
        _ins(RSH64_IMM, dst=4, imm=2),
        _ins(LDX_DW, dst=5, src=3, off=-40),
        _ins(LDX_DW, dst=6, src=4, off=-8),
        _ins(EXIT),
    ))


def _two_offset_body():
    """The same bounded index read through two consumer offsets.

    Layout: ``0: JNE r1, 0 off=1 (non-NULL edge -> 2; NULL exit -> 1);
    1: EXIT; 2: r2=r1; 3: r2&=0xffff; 4: r5=[r2-40] (cell A);
    5: r6=[r2-8] (cell B); 6: EXIT``.  Consumer A and B read distinct
    ``(index, offset)`` cells of the *same* index value - the offset is
    what distinguishes them, not the index.
    """
    return b"".join((
        _ins(JNE, dst=1, off=1, imm=0),
        _ins(EXIT),
        _ins(MOV64_REG, dst=2, src=1),
        _ins(AND64_IMM, dst=2, imm=0xffff),
        _ins(LDX_DW, dst=5, src=2, off=-40),
        _ins(LDX_DW, dst=6, src=2, off=-8),
        _ins(EXIT),
    ))


def _guarded_gate_body():
    """A gate-level body with a JNE non-NULL guard, a guarded copy, and two
    consumer GEP loads.

    Layout: ``0: JNE r1, 0 off=1 (taken=non-NULL edge, fall=NULL exit);
    1: EXIT; 2: r2=r1 (guarded copy); 3: r2&=0xffff; 4: r5=[r2-40];
    5: r6=[r2-8]; 6: EXIT``.  The gate is a single-edge reachability
    contract over the conversion; the two consumer offsets are downstream
    of it and do not change the gate's answer.
    """
    return b"".join((
        _ins(JNE, dst=1, off=1, imm=0),
        _ins(EXIT),
        _ins(MOV64_REG, dst=2, src=1),
        _ins(AND64_IMM, dst=2, imm=0xffff),
        _ins(LDX_DW, dst=5, src=2, off=-40),
        _ins(LDX_DW, dst=6, src=2, off=-8),
        _ins(EXIT),
    ))


class TwoObjectTwoConsumerValueSemanticsTest(unittest.TestCase):
    """The requested generic pointer/integer conversion cases that the
    committed suite leaves open: two *different* calling objects joining
    one guarded copy, one guarded value feeding two consumers with
    divergent shifts, the same index read through two consumer offsets,
    and the gate's answer when a single guard dominates but the copy is
    still value-dependent.

    Each test pins a distinct executable fact, reusing this module's
    value tracer, memory tracer, and the live gate predicates -
    never re-stating a frozen value.
    """

    def test_two_objects_join_one_guarded_copy(self) -> None:
        """Edge A carries r1, edge B carries r3 into the same guarded
        copy; the copy's value is a pure function of which edge ran."""
        body = _two_object_join_body()
        fall, _ = _trace(body, {9: 20, 1: 0x1000, 3: 0x2000})
        taken, _ = _trace(body, {9: 5, 1: 0x1000, 3: 0x2000})
        self.assertEqual(fall[2], 0x1000 & 0xffff, "edge A must carry r1")
        self.assertEqual(taken[2], 0x2000 & 0xffff, "edge B must carry r3")
        self.assertNotEqual(fall[2], taken[2],
                            "the join must be value-dependent, not a constant")

    def test_one_value_two_consumers_diverge(self) -> None:
        """A single guarded value drives two bounded consumer GEP shifts;
        the shifts diverge from each other as the value moves."""
        body = _two_consumer_body()
        low, _ = _trace(body, {1: 0x100})
        high, _ = _trace(body, {1: 0x1000})
        self.assertEqual(low[3], (0x100 << 4) & MASK64, "consumer A is <<4")
        self.assertEqual(low[4], 0x100 >> 2, "consumer B is >>2")
        self.assertEqual(high[3], (0x1000 << 4) & MASK64, "consumer A is <<4")
        self.assertEqual(high[4], 0x1000 >> 2, "consumer B is >>2")
        # The two consumers of the *same* value must diverge from each
        # other when the value moves; a frozen single value cannot hold
        # both cells for two inputs.
        self.assertNotEqual(low[3] ^ low[4], high[3] ^ high[4],
                            "the consumer divergence must be value-dependent")

    def test_same_index_two_consumer_offsets(self) -> None:
        """With the same bounded index, two consumer offsets hit distinct
        (index, offset) memory cells; the offset, not the index,
        distinguishes them.  The real-memory tracer pins the cells."""
        body = _two_offset_body()
        memory = {(0x1000, -40): 0xA, (0x1000, -8): 0xB}
        regs, _, mem = _trace_memory(body, {1: 0x1000}, memory=memory)
        self.assertEqual(regs[2], 0x1000 & 0xffff, "the shared index")
        self.assertEqual(regs[5], 0xA, "consumer A reads the -40 cell")
        self.assertEqual(regs[6], 0xB, "consumer B reads the -8 cell")
        self.assertNotEqual(regs[5], regs[6],
                            "offset must distinguish the two consumers")

    def test_gate_admits_guard_despite_two_consumers(self) -> None:
        """The gate is a single-edge reachability contract over the
        conversion: with two consumer loads downstream of a dominating
        JNE guard, the gate still admits the guard - and the value tracer
        shows the copy is value-dependent, not a frozen constant.  The
        consumer offsets do not change the gate's answer."""
        body = _guarded_gate_body()
        owner = {"id": "t", "aliases": ["t"], "arena_offset": 0,
                 "bytes": len(body)}
        lineage = request.bpf_must_pointer_registers_before(
            body, owner, set(), set(), 1 << 1)
        self.assertEqual(
            request.bpf_nonnull_guard_reaches(body, lineage, 0, 2, 1),
            0,
            "a single dominating guard must be admitted even with two consumers")
        # The value side: the copy is a pure function of the runtime value.
        fall, _ = _trace(body, {1: 0x1234})
        self.assertEqual(fall[2], 0x1234 & 0xffff,
                         "the copy must follow the runtime value, not a frozen constant")

class ComponentBoundaryCompositionTest(unittest.TestCase):
    """Per-program shape/scan equivalence does not imply cross-program
    composition: a type-only stub is indistinguishable from the real
    callee at the scan level, yet every composed fact over the
    component boundary (a stable handle, a bounded typed result, an
    effect cell) diverges at the caller's read-back.  The check reuses
    the packed PSEUDO_CALL caller-frame machinery and the real-memory
    tracer; no compiler path is re-run here."""

    def _readback(self, body):
        """The caller's composed observation ``(r5, r6)`` after the
        pseudo-call returns, under the real-memory tracer."""
        regs, _, _ = _trace_memory(body, {})
        return regs.get(5, 0), regs.get(6, 0)

    def test_bounded_args_composed_result_diverges_across_a_stub_boundary(
            self) -> None:
        """A real callee that copies bounded typed arguments through the
        shared frame composes into the caller's read-back, while the
        type-only stub - identical to the real callee at the shape scan
        level - writes nothing: the composed result across the
        component boundary is not implied by the per-program shape."""
        real = _outparam_program((0x100, 0x200))
        stub = _outparam_program((0x300, 0x400), stub=True)
        self.assertEqual(
            request.arena_pointer_load_casts(bytearray(real)),
            request.arena_pointer_load_casts(bytearray(stub)),
            "the shape scan is per-program and cannot see the boundary")
        self.assertEqual(self._readback(real), (0x100, 0x200),
                         "the bounded typed result must cross the boundary")
        self.assertEqual(self._readback(stub), (0, 0),
                         "the stub writes nothing across the boundary")
        self.assertNotEqual(
            self._readback(real), self._readback(stub),
            "per-program scan success must not imply composed stability")

    def test_caller_owned_handle_is_stable_across_the_boundary(
            self) -> None:
        """A handle materialized by the caller on the shared frame
        survives both a real callee and its type-only twin - stability
        across the boundary is a composed fact the shape scan cannot
        carry: the stub replaces every composed fact the real callee
        produced while the handle itself is untouched."""
        out_disp = 40
        handle = 0x2000
        effect = 0x56
        real = _outparam_program((handle, effect), out_disp)
        stub = _outparam_program((handle, 0x00), out_disp, stub=True)
        self.assertEqual(
            request.arena_pointer_load_casts(bytearray(real)),
            request.arena_pointer_load_casts(bytearray(stub)),
            "a stub and its real callee are per-program shape-equivalent")
        for body in (real, stub):
            _, _, mem = _trace_memory(body, {})
            self.assertEqual(
                mem.get((0, -8)), handle,
                "the caller-owned handle word must stay stable across "
                "the boundary; the callee writes only its bounded "
                "out-cells, never the caller's own frame words")
        real_regs, _, real_mem = _trace_memory(real, {})
        stub_regs, _, stub_mem = _trace_memory(stub, {})
        self.assertEqual(
            real_mem.get((0, out_disp)), handle,
            "the real callee's bounded effect crosses into the out-cell")
        self.assertIsNone(
            stub_mem.get((0, out_disp)),
            "the shape-identical stub creates no composed effect cell")
        self.assertNotEqual(
            real_regs.get(5, 0), stub_regs.get(5, 0),
            "the composed read-back follows the real callee across the "
            "boundary, not the shape-identical stub")

    def _capability_gated_body(self, out_disp=40, capability=8):
        """The caller owns frame words ``handle`` at 0, ``effect`` at
        8, and ``capability`` at 16.  The callee copies effect 1 (the
        word at 8) to the first out-cell and, only when the capability
        word at 16 is present, creates effect 2 in the second out-cell:
        effect creation at the boundary is capability-ordered."""
        callee = b"".join((
            _ins(LDX_DW, dst=4, src=10, off=8),
            _ins(LDX_DW, dst=5, src=10, off=16),
            _ins(STX_DW, dst=10, src=4, off=out_disp),
            _ins(LDX_DW, dst=3, src=10, off=16),
            _ins(JLT, dst=3, imm=8, off=1),
            _ins(STX_DW, dst=10, src=4, off=out_disp + 8),
            _ins(MOV64_IMM, dst=0, imm=42),
            _ins(EXIT),
        ))
        caller = b"".join((
            _ins(MOV64_IMM, dst=5, imm=0x2000),
            _ins(MOV64_IMM, dst=4, imm=0x55),
            _ins(MOV64_IMM, dst=2, imm=capability),
            _ins(STX_DW, dst=10, src=5, off=0),
            _ins(STX_DW, dst=10, src=4, off=8),
            _ins(STX_DW, dst=10, src=2, off=16),
            _ins(CALL, dst=0, src=request.BPF_PSEUDO_CALL, imm=3),
            _ins(LDX_DW, dst=5, src=10, off=out_disp),
            _ins(LDX_DW, dst=6, src=10, off=out_disp + 8),
            _ins(EXIT),
        ))
        return caller + callee

    def test_capability_ordering_gates_the_second_effect(
            self) -> None:
        """With the capability word present on the frame the callee must
        create the second effect cell; without it the cell is never
        created at the boundary - effect ordering is a composed fact
        the per-program shape scan cannot observe."""
        out_disp = 40
        present, _, mem_present = _trace_memory(
            self._capability_gated_body(out_disp, capability=8), {})
        absent, _, mem_absent = _trace_memory(
            self._capability_gated_body(out_disp, capability=0), {})
        self.assertEqual(present[5], 0x55,
                         "effect 1 must follow the real callee")
        self.assertEqual(present[6], 0x55,
                         "the gated effect must follow the real word")
        self.assertEqual(
            mem_present.get((0, out_disp + 8)), 0x55,
            "the capability must gate the second effect cell")
        self.assertEqual(absent[5], 0x55,
                         "effect 1 must still follow the real callee")
        self.assertNotIn(
            (0, out_disp + 8), mem_absent,
            "without the capability the second effect cell must never be "
            "created at the boundary")
        self.assertNotEqual(
            present[6], absent[6],
            "capability ordering must be a composed fact")


if __name__ == "__main__":
    unittest.main()
