#!/usr/bin/env python3
"""The 717 caller-frame lost-effect frontier, and what `dd0dd01` does not cover.

`results/upstream-jit-return-effects-snapshot-a760-kvm-20260920` is the first
gate whose request is internally coherent — its three kfunc BTF ids all name
the kernel it is packed against (`upstream_repro_kfunc_btf_identity.py` passes
on it) — and it still fails in the verifier, after 1,694 instructions:

    102148: r1 = *(u64 *)(r8 +0)    ; R1=0         <- aggregate field +0 is 0
    102149: *(u64 *)(r10 -16) = r1  ; fp-16=0
    102165: r8 = *(u64 *)(r10 -16)  ; R8=0
    102166: r1 = r8
    102167: call ...
      716: r6 = r1                  ; frame6: R6=0
      717: r7 = *(u64 *)(r6 +8)
    R6 invalid mem access 'scalar'

`r8 = fp[3]-240` is a pointer into an ancestor BPF frame: the caller's
`struct path` aggregate.  Field +8 (dentry) is a live arena pointer, but field
+0 (mnt) is the zero the frame was initialised with, because the callee that
is contracted to fill both fields (`path_lookupat`, whose
`typed_aggregate_call_outputs` record names `do_tmpfile:4->path_lookupat:2:122`
with `pointer_fields` at offsets 0 and 8) had its write to field 0 dropped on
the way back to the caller.  The zero is then loaded, spilled, passed to the
callee that dereferences it, and rejected.  It is the same class as the earlier
713 reject, one nesting deeper.

`dd0dd01` "Carry caller-frame pointer effects across component returns" is the
producer-side fix for exactly this class, and this suite *validates it*: its
contextual pseudo-call/return pass does carry a callee's write through a
caller-frame pointer when the caller still holds that frame pointer in a
register (the control below, which mirrors the regression dd0dd01 added).  The
frontier it does not cover is the same effect once the frame pointer has been
spilled to and reloaded from the BPF stack: the scan records the register's
*class* through the spill but not its *frame identity*, so the callee's write
is no longer attributed to the caller's frame and the caller's reload of the
written field gets no cast.  The real 717 log shows exactly that spill
(102149 stores, 102165 reloads), and running the scan over the real
`.build/tujr-return-effects-snapshot-a760/program.bpf.bin` reports no cast at
or near the reject site.

Both programs below differ in exactly one thing: whether the caller's
aggregate pointer is spilled and reloaded before the call.
"""
import os
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_upstream_jit_request as req

FP = req.BPF_REG_FP
ROOT = Path(__file__).resolve().parents[2]


def insn(code, regs, off, imm):
    return struct.pack('<BBhi', code, regs, off, imm)


def regs_byte(src, dst):
    return (src << 4) | dst


def mpv_pair(dst, slot):
    """Low half of an LDDW PSEUDO_MAP_VALUE pair for the given slot."""
    return (insn(0x18, regs_byte(req.BPF_PSEUDO_MAP_VALUE, dst), 0, slot)
            + insn(0, 0, 0, 0))


def ldx_dword(dst, src, off):
    return insn(0x79, regs_byte(src, dst), off, 0)


def stx_dword(src, dst, off):
    return insn(0x7b, regs_byte(src, dst), off, 0)


def mov_reg(src, dst):
    return insn(req.BPF_MOV64_REG, regs_byte(src, dst), 0, 0)


def add_imm(dst, imm):
    return insn(0x07, regs_byte(0, dst), 0, imm)


def call_pseudo(offset):
    return insn(req.BPF_CALL, regs_byte(req.BPF_PSEUDO_CALL, 0), 0, offset)


def exit_():
    return insn(0x95, 0, 0, 0)


def caller_frame_effect(spill_aggregate_pointer):
    """A callee writes one arena WORD through a caller-frame pointer into the
    caller's aggregate, and the caller reloads that field and uses it as a
    base.  `spill_aggregate_pointer` inserts a store+reload of the aggregate
    pointer before the call, so the frame identity must survive the stack."""
    program = bytearray()
    program += mpv_pair(3, slot=3)              # 0, 1  r3 = map value slot 3
    program += ldx_dword(3, 3, 0)               # 2     r3 = WORD (arena address)
    program += stx_dword(3, FP, -8)             # 3     fp-8 = WORD (the source)
    program += mov_reg(FP, 1) + add_imm(1, -24)  # 4, 5  r1 = &aggregate (fp-24)
    if spill_aggregate_pointer:
        program += stx_dword(1, FP, -16)        # 6     spill the frame pointer
        program += ldx_dword(1, FP, -16)        # 7     reload it (identity lost)
    program += mov_reg(FP, 2) + add_imm(2, -8)   # r2 = &source (fp-8)
    program += call_pseudo(3)                   # call the callee below
    program += ldx_dword(1, FP, -24)            # caller reloads aggregate field 0
    program += ldx_dword(1, 1, 48)              # and dereferences it (the reject)
    program += exit_()
    program += ldx_dword(3, 2, 0)               # callee: r3 = *(r2)
    program += stx_dword(3, 1, 0)               # *(r1) = r3, into the caller frame
    program += exit_()
    return program


def dereference_site(program):
    """Index of the `*(r1 + 48)` load, the shape the verifier rejects."""
    for index in range(len(program) // 8):
        code, regs, off, immediate = struct.unpack_from('<BBhi', program, index * 8)
        if code == 0x79 and off == 48 and regs >> 4 != FP:
            return index
    raise AssertionError("the fixture has no aggregate dereference")


class CallerFrameEffectTest(unittest.TestCase):
    def test_the_control_effect_is_carried_when_the_pointer_stays_in_a_register(self):
        # dd0dd01's own regression shape: the caller still holds the frame
        # pointer, so the callee's write reaches the caller's aggregate and the
        # caller's reload of that field is cast.
        program = caller_frame_effect(spill_aggregate_pointer=False)
        site = dereference_site(program)
        casts = req.arena_pointer_load_casts(bytearray(program), frozenset({0}))
        self.assertIn((site, 1), casts)

    def test_the_effect_is_lost_once_the_frame_pointer_is_spilled(self):
        # The 717 frontier: the same effect, but the pointer was spilled to and
        # reloaded from the stack.  The scan keeps the class through the spill
        # but not the frame identity, so the callee's write is no longer
        # attributed to the caller and the reloaded field gets no cast -- the
        # verifier then rejects the dereference exactly as a760 does at 717.
        program = caller_frame_effect(spill_aggregate_pointer=True)
        site = dereference_site(program)
        casts = req.arena_pointer_load_casts(bytearray(program), frozenset({0}))
        self.assertNotIn((site, 1), casts)

    def test_the_retained_a760_program_reproduces_the_same_miss(self):
        # The real frontier, pinned to the retained artifact.  The scan over
        # the whole 137,570-instruction program reports no cast for the callee
        # dereference at packed instruction 717, which is why the gate dd0dd01
        # packed still fails there.  A full scan takes minutes, so it is opt-in
        # and the fast synthetic pair above is the always-on reproduction.
        if os.environ.get("EBPFOS_CALLER_FRAME_SCAN") != "1":
            self.skipTest("set EBPFOS_CALLER_FRAME_SCAN=1 to scan the real program")
        program_path = (ROOT / ".build/tujr-return-effects-snapshot-a760"
                        / "program.bpf.bin")
        if not program_path.exists():
            self.skipTest("the retained a760 program is not present")
        casts = req.arena_pointer_load_casts(
            bytearray(program_path.read_bytes()))
        self.assertNotIn(717, {index for index, _ in casts})


if __name__ == "__main__":
    unittest.main()
