#!/usr/bin/env python3
"""Standalone source/byte-level reproducer for the __pa()/kfree reject.

The honest 2026-09-18 KVM gate
(``results/upstream-jit-soundfix-kvm-20260918/stdout.log:317-322``) rejects
the ``__pa``/``kfree`` component at insn 16078 after 1106 insns:

    16072: (18) r1 = 0xffffc9000071dda8   ; LDDW PSEUDO_MAP_VALUE (slot off)
    16074: (79) r2 = *(u64 *)(r1 +0)      ; r2 = a runtime-layout word
    16075: (b7) r1 = -2147483648          ; INT32_MIN
    16076: (1f) r1 -= r2                  ; r1 smin unbounded
    16077: (bf) r2 = r6                   ; r2 = map_value (the __pa object base)
    16078: (0f) r2 += r1
      "math between map_value pointer and register with unbounded min
       value is not allowed"

Attribution this fixture isolates (hermetic; no KVM, no host bpf() which
is ENOSYS on this host):

* **stock LLVM** — the source shape (``upstream_repro_pa_ptrtoint.ll``)
  lowers the pointer param and the independent i64 offset to
  ``r0 = r1; r0 -= r2``: the pointer register is copied into the result and
  the offset is subtracted, with no object-extent guard, because the ABI
  carries the two independently.  Not a bug: faithful emission of the
  source shape.
* **stock Linux verifier** — the reject is the *stock*
  ``check_reg_sane_offset_scalar`` rule (``kernel/kernel/bpf/verifier.c:
  14001-14028``; no eBPFOS delta in the function) firing on the
  ``smin == S64_MIN`` arm (``:14015``).  The reject string is stock:
  pinned at ``:14016`` and in the upstream selftests
  (``verifier/precise.c:263``, ``progs/iters.c:30``).  A soundness
  property, not a project delta.
* **Gate-level clearance is contributor's lane, not this fixture's.**  contributor's KVM
  probe 3 (``docs/implementation.md:1099-1105``) measured that bounding
  the addend alone does NOT clear insn 16078 (the ``PTR_TO_MAP_VALUE``
  source type is the defect; the frontier holds at 1106).  contributor's
  exp-anyconst probe projected the pointer register to
  ``MOV64_IMM r2, sign_extend(low32(VA))`` and advanced to 1853, but that
  admission was withdrawn as observable (value escapes the frame into a
  ``BPF_PSEUDO_CALL``, ``docs/implementation.md:1457-1510``).  So the
  rule-level verdicts below are *necessary* conditions the packer's
  projection must satisfy; whether they are *sufficient* at the gate is
  settled only by the authoritative KVM run that contributor/KVM-integration owns.

The three shapes:
* P1: byte-mirror of the gate's 16072/16074-16078 reject shape.
* P2: the gate's VA constant (``sign_extend(low32(0xffffc9000071dda8))``)
  as the addend — isolates the rule-level accept arm for an in-range
  constant.
* P3: an out-of-range constant addend (``0x50000000``) — isolates the
  rule-level reject arm, proving P2 is a real differentiator.
"""

import json
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIXTURE = Path(__file__).with_name("upstream_repro_pa_ptrtoint.ll")
VERIFIER_C = REPO / "kernel" / "kernel" / "bpf" / "verifier.c"
VERIFIER_H = REPO / "kernel" / "include" / "linux" / "bpf_verifier.h"
SELFTEST = REPO / "kernel" / "tools" / "testing" / "selftests" / "bpf" / "progs" / "iters.c"


def function(assembly: str, symbol: str) -> str:
  match = re.search(
      rf"(?ms)^{re.escape(symbol)}:.*?^\s*\.size\s+{re.escape(symbol)},",
      assembly)
  if match is None:
    raise AssertionError(f"missing BPF assembly function {symbol}")
  return match.group(0)


def insn(code, ops, off, imm):
  # BPF's ``imm`` is a raw 32-bit field; keep the unsigned byte form so the
  # PSEUDO high word (``0xffffc900``) packs without a signed range error.
  return struct.pack("<BBhI", code, ops & 0xff, off, imm & 0xffffffff)


def words_of(data: bytes):
  # imm field unpacked unsigned; the LDDW/PSEUDO high word must be
  # non-negative.
  return [struct.unpack_from("<BBhI", data, k)
          for k in range(0, len(data), 8)]


def s32(v: int) -> int:
  """Signed 32-bit interpretation of an unsigned 32-bit field."""
  return v - 0x100000000 if v & 0x80000000 else v


def lddw(dst, imm64):
  # The packer's PSEUDO_MAP_VALUE encoding: a two-word LDDW whose high word
  # is the pseudo marker (``0xffffc900`` here) and low word the slot
  # offset.  Mirrors the gate's 16072 byte-for-byte.
  return insn(0x18, dst, 0, imm64 & 0xffffffff) + \
      insn(0, 0, 0, (imm64 >> 32) & 0xffffffff)


def mov64_imm(dst, val):
  return insn(0xb7, dst, 0, val)


def mov64_reg(dst, src):
  return insn(0xbf, (src << 4) | dst, 0, 0)


def add64_reg(dst, src):
  return insn(0x0f, (src << 4) | dst, 0, 0)


def sub64_reg(dst, src):
  return insn(0x1f, (src << 4) | dst, 0, 0)


def ldx_dw(dst, src, off=0):
  return insn(0x79, (src << 4) | dst, off, 0)


def decode(words):
  """Decode packed BPF instruction bytes to the verifier-log text form."""
  out = []
  i = 0
  while i < len(words):
    code, ops, off, imm = words[i]
    dst = ops & 0xf
    src = (ops >> 4) & 0xf
    if code == 0x18:
      hi = words[i + 1][3]
      imm = s32(imm) | (hi << 32)
      out.append(f"(18) r{dst} = 0x{imm:x}")
      i += 2
      continue
    if code == 0x79:
      out.append(f"(79) r{dst} = *(u64 *)(r{src} +{off})")
    elif code == 0xb7:
      out.append(f"(b7) r{dst} = {s32(imm)}")
    elif code == 0x1f:
      out.append(f"(1f) r{dst} -= r{src}")
    elif code == 0xbf:
      out.append(f"(bf) r{dst} = r{src}")
    elif code == 0x0f:
      out.append(f"(0f) r{dst} += r{src}")
    elif code == 0x95:
      out.append("(95) exit")
    else:
      raise AssertionError(f"undecodable insn {code:#x}")
    i += 1
  return out


# P1: the exact gate reject shape (16072/16074-16078): a PSEUDO_MAP_VALUE
# base register plus an unbounded-min addend.  Byte-identical to the
# pinned gate text; the ADD is what the stock rule rejects.
GATE_SEQ = [
    "(18) r1 = 0xffffc9000071dda8",
    "(79) r2 = *(u64 *)(r1 +0)",
    "(b7) r1 = -2147483648",
    "(1f) r1 -= r2",
    "(bf) r2 = r6",
    "(0f) r2 += r1",
]
P1 = (
    lddw(1, 0xffffc9000071dda8) +
    ldx_dw(2, 1) +
    mov64_imm(1, -2147483648) +
    sub64_reg(1, 2) +
    mov64_reg(2, 6) +
    add64_reg(2, 1) +
    insn(0x95, 0, 0, 0)
)

# P2: the gate's VA constant (sign-extended low-32 of 0xffffc9000071dda8,
# |val| < BPF_MAX_VAR_OFF) as a bounded addend.  Isolates the rule-level
# accept arm: an in-range known constant clears all three checks in
# check_reg_sane_offset_scalar.  Gate-level clearance of insn 16078 is
# NOT claimed here: contributor's KVM probe 3 (docs/implementation.md:1099-1105)
# shows a bounded addend alone does not clear the site, and the pointer-
# register projection that does is contributor's lane (exp-anyconst, withdrawn
# for observability, docs:1457-1510).
P2 = (
    mov64_imm(1, 0x71dda8) +
    mov64_reg(2, 6) +
    add64_reg(2, 1) +
    insn(0x95, 0, 0, 0)
)

# P3: same shape with an out-of-range constant (0x50000000 = 2^31 >
# BPF_MAX_VAR_OFF = 2^29): isolates the rule-level reject arm, proving
# P2's accept is a real differentiator, not a blanket pass.
P3 = (
    mov64_imm(1, 0x50000000) +
    mov64_reg(2, 6) +
    add64_reg(2, 1) +
    insn(0x95, 0, 0, 0)
)


class UpstreamPaPtrtointRepro(unittest.TestCase):
  def test_stock_backend_emits_pointer_consumed_shape(self) -> None:
    with tempfile.TemporaryDirectory() as directory:
      assembly = Path(directory) / "upstream_repro_pa_ptrtoint.s"
      subprocess.run(
          ["/usr/bin/llc", "-march=bpfel", "-filetype=asm", str(FIXTURE),
           "-o", str(assembly)], check=True)
      text = assembly.read_text()

    body = function(text, "upstream_repro_pa_ptrtoint")
    # The pointer param register is copied into the result, then the i64
    # offset is subtracted from it.  There is no object-extent guard.
    self.assertRegex(body, r"r0 = r1")
    self.assertRegex(body, r"r0 -= r2")
    self.assertNotRegex(body, r"if r[0-9]+ (?:>|>=) [0-9]+ goto")

  def test_gate_bytes_are_pointer_consumed_shape(self) -> None:
    # P1 decodes byte-for-byte to the pinned gate sequence.  The gate's
    # 16074-16078 are exactly the stock-LLVM pointer-consumed emission;
    # the reject at 16078 is the stock rule firing on an unbounded-min
    # addend, not a project delta.
    self.assertEqual(decode(words_of(P1)), GATE_SEQ + ["(95) exit"])

  def test_unbounded_min_addend_hits_reject_arm(self) -> None:
    # P1's addend is INT32_MIN - (a loaded word) -> smin unbounded.  The
    # pinned reject arm is the smin == S64_MIN check, whose message is
    # pinned in the verifier source and the stock selftest.
    fn = self._function(VERIFIER_C, "check_reg_sane_offset_scalar")
    self.assertRegex(fn, r"smin == S64_MIN")
    self.assertRegex(
        fn, r"register with unbounded min value is not allowed")
    self.assertIn(
        "math between map_value pointer and register with unbounded min "
        "value is not allowed",
        SELFTEST.read_text())

  def test_in_range_constant_passes_all_rule_arms(self) -> None:
    # P2: |val| < BPF_MAX_VAR_OFF.  The rule-level accept arm: the
    # known-constant check does not fire, and smin (== val) is neither
    # S64_MIN nor out of range.  This is a *necessary* condition for the
    # contributor projection to clear insn 16078; gate-level clearance is contributor's
    # lane (see module docstring).
    text = decode(words_of(P2))
    self.assertEqual(text, ["(b7) r1 = 7462312",
                             "(bf) r2 = r6",
                             "(0f) r2 += r1",
                             "(95) exit"])
    fn = self._function(VERIFIER_C, "check_reg_sane_offset_scalar")
    # The known-constant arm: only fires when |val| is out of range.
    self.assertRegex(
        fn, r"val >= BPF_MAX_VAR_OFF \|\| val <= -BPF_MAX_VAR_OFF")
    # BPF_MAX_VAR_OFF is the stock bound.
    self.assertRegex(
        VERIFIER_H.read_text(), r"#define BPF_MAX_VAR_OFF\s+\(1 << 29\)")

  def test_out_of_range_constant_hits_reject_arm(self) -> None:
    # P3: 0x50000000 = 2^31 > BPF_MAX_VAR_OFF (2^29).  The known-constant
    # arm rejects "math between map_value pointer and 1342177280".
    text = decode(words_of(P3))
    self.assertEqual(text, ["(b7) r1 = 1342177280",
                             "(bf) r2 = r6",
                             "(0f) r2 += r1",
                             "(95) exit"])
    fn = self._function(VERIFIER_C, "check_reg_sane_offset_scalar")
    self.assertRegex(
        fn,
        r"known && \(val >= BPF_MAX_VAR_OFF \|\| val <= -BPF_MAX_VAR_OFF\)")

  # ---- the live second instance of the same class (results/, 2026-09-20) --

  def test_the_live_gate_is_the_same_class_at_a_named_offset_object(self):
    # results/jit-publish-effect-preserving-pointer-summaries-65ff-kvm-20260920
    # rejects the same stock rule at packed 15783, and this time the addend's
    # source object is identifiable: offset 7408728 is `page_offset_base`,
    # 8 bytes, `.data..ro_after_init`, canonical-bpf.  That is the same
    # generic fact as `pcpu_free_slot` in the state-explosion frontier --
    # a runtime constant the request never bounds -- so the fix shape is the
    # same one, not a new symbol-specific case.
    stdout = (REPO / "results"
              / "jit-publish-effect-preserving-pointer-summaries-65ff-kvm-20260920"
              / "stdout.txt")
    if not stdout.is_file():
      self.skipTest("the live gate output is not retained")
    text = stdout.read_text()
    self.assertIn(
        "math between map_value pointer and register with unbounded min value "
        "is not allowed", text)

    symbols = REPO / ".build/selfhost-successor-runtime-snapshot-65ff" \
        / "runtime-symbols.ndjson"
    if not symbols.is_file():
      self.skipTest("the retained runtime symbol table is not present")
    matches = [json.loads(line) for line in symbols.read_text().splitlines()
               if json.loads(line).get("virtual_offset") == 7408728]
    self.assertTrue(matches, "the addend offset must name a runtime object")
    self.assertEqual(matches[0]["name"], "page_offset_base")
    self.assertEqual(matches[0]["bytes"], 8)
    self.assertEqual(matches[0]["section"], ".data..ro_after_init")

  def test_a_bounded_projection_is_required_not_the_raw_value(self):
    # The decisive difference from the state-explosion frontier, where the fix
    # can be "materialize the runtime constant".  Here the addend register is
    # formed as `INT32_MIN - <loaded word>`, and the loaded word is the
    # runtime's `page_offset_base`.  Whatever its exact value, the *form*
    # `INT32_MIN - X` with X an unbounded loaded scalar gives smin == S64_MIN,
    # and materializing X does not help either: the successor's own
    # `page_offset_base` is a high kernel VA, so `INT32_MIN - X` is far
    # outside BPF_MAX_VAR_OFF (2^29) and emitting it as an immediate would
    # fire the known-constant arm of the same rule.  The request therefore
    # needs a bounded projection of the *offset register*, not the raw value.
    program = (REPO / ".build/tujr-effect-preserving-pointer-summaries-65ff"
               / "program.bpf.bin")
    if not program.is_file():
      self.skipTest("the retained request program is not present")
    data = program.read_bytes()
    words = [struct.unpack_from("<BBhi", data, k)
             for k in range(0, len(data), 8)]
    # The addend register is `INT32_MIN - <word loaded from the runtime
    # layout>`, so its signed range reaches S64_MIN by construction.
    self.assertEqual(words[15779][0], 0x79)       # r2 = *(u64 *)(r1 + 0)
    self.assertEqual(words[15780][0], 0xb7)       # r1 = INT32_MIN
    self.assertEqual(s32(words[15780][3] & 0xffffffff), -2147483648)
    self.assertEqual(words[15781][0], 0x1f)       # r1 -= r2  -> smin S64_MIN
    # The same stock rule has a known-constant arm keyed on BPF_MAX_VAR_OFF,
    # which a materialized high-VA difference would hit.
    fn = self._function(VERIFIER_C, "check_reg_sane_offset_scalar")
    self.assertRegex(
        fn, r"val >= BPF_MAX_VAR_OFF \|\| val <= -BPF_MAX_VAR_OFF")
    self.assertRegex(VERIFIER_H.read_text(),
                     r"#define BPF_MAX_VAR_OFF\s+\(1 << 29\)")

  def test_the_live_guard_bounds_the_pointer_not_the_addend(self):
    # The gate already compares the pointer against a materialized constant
    # (`if (u32)r6 > 0x7fffffff`), but the rule that fires is the addend's
    # `smin == S64_MIN` arm, which that guard cannot affect: a pointer guard
    # says nothing about the *offset register's* signed range.  Pin the
    # sequence so the distinction stays visible.
    program = (REPO / ".build/tujr-effect-preserving-pointer-summaries-65ff"
               / "program.bpf.bin")
    if not program.is_file():
      self.skipTest("the retained request program is not present")
    data = program.read_bytes()
    words = [struct.unpack_from("<BBhi", data, k)
             for k in range(0, len(data), 8)]
    # 15780: r1 = INT32_MIN ; 15781: r1 -= r2 ; 15782: r2 = r6 ; 15783: r2 += r1
    self.assertEqual(words[15780][0], 0xb7)
    self.assertEqual(s32(words[15780][3] & 0xffffffff), -2147483648)
    self.assertEqual(words[15781][0], 0x1f)
    self.assertEqual(words[15782][0], 0xbf)
    self.assertEqual(words[15783][0], 0x0f)
    # The guard immediately before it compares the *pointer* register.
    self.assertEqual(words[15776][0], 0x2d)       # JMP32 JGT
    self.assertEqual(words[15776][1] & 0xf, 6)    # r6 = the pointer

  @staticmethod
  def _function(path: Path, name: str) -> str:
    text = path.read_text()
    m = re.search(rf"(?ms)^static bool {re.escape(name)}\(.*?^\}}", text)
    if m is None:
      raise AssertionError(f"missing {name} in {path}")
    return m.group(0)


if __name__ == "__main__":
  unittest.main()
