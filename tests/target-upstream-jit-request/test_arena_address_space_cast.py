import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_upstream_jit_request as req

# BPF regs byte is (src_reg << 4) | dst_reg.


def insn(code, regs, off, imm):
    return struct.pack('<BBhi', code, regs, off, imm)


def regs_byte(src, dst):
    return (src << 4) | dst


def mpv_low(dst, slot=1):
    """Low half of an LDDW PSEUDO_MAP_VALUE pair for the given map slot."""
    return insn(0x18, regs_byte(req.BPF_PSEUDO_MAP_VALUE, dst), 0, slot)


def mpv_pair(dst, slot=1):
    return mpv_low(dst, slot) + insn(0, 0, 0, 0)


def ldx_dword(dst, src, off):
    """LDX_DW dst = *(u64*)(src+off)."""
    return insn(0x79, regs_byte(src, dst), off, 0)


def deref_program():
    """Slot-1 map value, load the pointer word (r2), then deref it through
    ->cred.  The deref base r2 is a WORD, so a cast must be inserted before
    the deref (instruction 3)."""
    return bytearray(
        mpv_pair(1)
        + ldx_dword(2, 1, 0)
        + ldx_dword(1, 2, 1360)
        + insn(0x95, 0, 0, 0))


class ArenaPointerLoadCastScanTest(unittest.TestCase):
    def test_word_dereference_is_found(self):
        self.assertEqual(req.arena_pointer_load_casts(deref_program()),
                         [(3, 2)])

    def test_existing_cast_is_not_repeated_but_loaded_word_still_is(self):
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_REG, regs_byte(2, 2), 1, 1)
            + ldx_dword(3, 2, 8)
            + ldx_dword(0, 3, 16)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(5, 3)])

    def test_exit_only_program_has_no_casts(self):
        prog = bytearray(insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_plain_scalar_base_needs_no_cast(self):
        # r2 is a nonzero immediate scalar, not an arena word: no cast.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_IMM, 2, 0, 7)
            + ldx_dword(1, 2, 8)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_literal_null_base_is_cast(self):
        # Linux deliberately dereferences a null pointer here: ma_pivots()
        # returns NULL for a maple_dense node (lib/maple_tree.c:582-583) and
        # -fno-delete-null-pointer-checks (kernel/Makefile:925) keeps the
        # pivots[0] load (lib/maple_tree.c:2032, in mtree_range_walk).  The
        # verifier rejects that base as "invalid mem access 'scalar'"
        # (verifier.c:7189-7192), so the literal-zero base must be cast.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_IMM, 2, 0, 0)
            + ldx_dword(1, 2, 8)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(4, 2)])

    def test_literal_zero_is_arithmetic_identity(self):
        # "scalar + 0" is still a scalar: the zero must not promote the other
        # operand, or the promoted base would receive a cast that truncates it
        # to 32 bits.  "0 + 0" stays a provable zero and is cast on use.
        plain_plus_zero = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_IMM, 2, 0, 7)
            + insn(req.BPF_MOV64_IMM, 3, 0, 0)
            + insn(req.BPF_ADD64_REG, regs_byte(3, 2), 0, 0)
            + ldx_dword(1, 2, 8)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(plain_plus_zero), [])
        zero_plus_zero = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_IMM, 2, 0, 0)
            + insn(req.BPF_MOV64_IMM, 3, 0, 0)
            + insn(req.BPF_ADD64_REG, regs_byte(3, 2), 0, 0)
            + ldx_dword(1, 2, 8)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(zero_plus_zero), [(6, 2)])

    def test_slot2_map_value_word_dereference_is_found(self):
        # The strcmp exec path passes a word loaded through the slot-2
        # immutable-resource view as a pointer argument; dereferencing it must
        # be cast exactly like the slot-1 word (v7 verifier:
        # "R2 invalid mem access 'scalar'" at the callee deref).
        prog = bytearray(
            mpv_pair(1, slot=2)
            + ldx_dword(2, 1, 0)
            + ldx_dword(1, 2, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(3, 2)])

    def test_slot1_pointer_word_masked_by_bitwise_op_is_found(self):
        # offset_in_page(addr) on a slot-1 pointer: r4 is PTR_TO_MAP_VALUE
        # straight out of the LDDW and `r4 &= 4095` is rejected ("R4 bitwise
        # operator &= on pointer prohibited").  The arena class admits any ALU
        # op, so the same cast normalizes the masked operand.  The following
        # `== 0` compare is untouched: PTR_TO_ARENA is not in reg_not_null, so
        # the verifier keeps exploring both branches exactly as for a scalar.
        prog = bytearray(
            mpv_pair(4)
            + insn(req.BPF_AND64_IMM, 4, 0, 4095)
            + insn(req.BPF_JEQ_IMM, 4, 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(2, 4)])

    def test_bitwise_op_on_scalar_word_needs_no_cast(self):
        # A word *loaded* from a slot-1 pointer (WORD) is a scalar: masking a
        # scalar is legal, so only the whole unloaded pointer (MPV) needs the
        # cast.  The two classes must stay distinct.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_AND64_IMM, 2, 0, 4095)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_bitwise_op_on_plain_scalar_needs_no_cast(self):
        # A mask on an ordinary scalar must not collect a cast: only the
        # authenticated pointer classes are verifier-illegal as operands.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_IMM, 2, 0, 1234)
            + insn(req.BPF_AND64_IMM, 2, 0, 4095)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_bitwise_op_on_source_register_needs_no_cast(self):
        # `r2 &= r3` is illegal too, but the reject names the destination and
        # the cast is inserted for the destination register only; a scalar
        # source must not produce a second site.
        prog = bytearray(
            mpv_pair(2)
            + insn(req.BPF_MOV64_IMM, 3, 0, 4095)
            + insn(0x5f, regs_byte(3, 2), 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(3, 2)])

    def test_bitwise_op_on_arena_register_needs_no_cast(self):
        # An already-cast arena register admits any ALU op; the class carried
        # through the bitwise op stays ARENA and must not collect again.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_REG, regs_byte(2, 2), 1, 1)
            + insn(req.BPF_AND64_IMM, 2, 0, 4095)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_slot1_pointer_word_subtracting_a_scalar_word_is_found(self):
        # `r8 -= r0` where r8 is a slot-1 map value and r0 a 64-bit word
        # loaded through it (an arena address with an unprovable minimum) is
        # rejected by `check_reg_sane_offset_scalar`: "math between map_value
        # pointer and register with unbounded min value is not allowed".  The
        # cast on the *destination* makes r8 PTR_TO_ARENA, whose class admits
        # any ALU op, and the pinned x86 JIT lowers the imm==1 cast to a
        # 32-bit zero-extending self mov, so the executed value is the same.
        prog = bytearray(
            mpv_pair(8)
            + ldx_dword(0, 8, 0)
            + insn(req.BPF_SUB64_REG, regs_byte(0, 8), 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(3, 8)])

    def test_subtracting_a_constant_scalar_needs_no_cast(self):
        # A constant scalar is the ZERO class and the verifier bounds it, so
        # `r8 -= 8` is legal as written; casting it would needlessly truncate
        # a provably-zero value to 32 bits.
        prog = bytearray(
            mpv_pair(8)
            + ldx_dword(0, 8, 0)
            + insn(req.BPF_MOV64_IMM, 0, 0, 8)
            + insn(req.BPF_SUB64_REG, regs_byte(0, 8), 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_subtracting_from_an_already_cast_arena_register_needs_no_cast(self):
        # An already-cast destination admits any ALU op already.
        prog = bytearray(
            mpv_pair(8)
            + ldx_dword(0, 8, 0)
            + insn(req.BPF_MOV64_REG, regs_byte(8, 8), 1, 1)
            + insn(req.BPF_SUB64_REG, regs_byte(0, 8), 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_subtracting_from_a_plain_scalar_needs_no_cast(self):
        # A subtraction on plain scalars is not pointer arithmetic.
        prog = bytearray(
            mpv_pair(8)
            + ldx_dword(0, 8, 0)
            + insn(req.BPF_MOV64_IMM, 8, 0, 4096)
            + insn(req.BPF_SUB64_REG, regs_byte(0, 8), 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [])

    def test_subtraction_lowering_places_the_cast_immediately_before_it(self):
        # The destination cast is emitted at `insertions[site]`, hence one
        # slot before the untouched SUB and after the loop-carried write.
        prog = bytearray(
            mpv_pair(8)
            + ldx_dword(0, 8, 0)
            + insn(req.BPF_SUB64_REG, regs_byte(0, 8), 0, 0)
            + insn(req.BPF_MOV64_REG, regs_byte(8, 0), 0, 0)
            + insn(0x95, 0, 0, 0))
        count, old_to_new, _ = req.apply_arena_pointer_lowering(prog, 5)
        self.assertEqual(count, 1)
        sub = old_to_new[3]
        self.assertEqual(struct.unpack_from('<BBhi', prog, (sub - 1) * 8),
                         (req.BPF_MOV64_REG, regs_byte(8, 8),
                          req.BPF_ADDR_SPACE_CAST, 1))
        self.assertEqual(struct.unpack_from('<BBhi', prog, sub * 8),
                         (req.BPF_SUB64_REG, regs_byte(0, 8), 0, 0))

    def test_literal_null_base_lowering_inserts_addr_space_cast(self):
        # The emitted cast is MOV64_REG dst,dst with off=BPF_ADDR_SPACE_CAST
        # and imm=1, immediately before the null-base dereference.  The JIT's
        # insn_is_cast_user returns exactly zero for a zero lower word, so the
        # dereference still faults on NULL as in native Linux.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + insn(req.BPF_MOV64_IMM, 2, 0, 0)
            + ldx_dword(1, 2, 8)
            + insn(0x95, 0, 0, 0))
        cast_count, old_to_new, _landing = req.apply_arena_pointer_lowering(
            prog, 5)
        # old_to_new[4] is the deref (old index 3 is the LDDW high half), so
        # the cast sits one slot before it.
        self.assertEqual(struct.unpack_from(
            '<BBhi', prog, (old_to_new[4] - 1) * 8),
            (req.BPF_MOV64_REG, regs_byte(2, 2),
             req.BPF_ADDR_SPACE_CAST, 1))

    def test_other_map_value_slots_need_no_cast(self):
        # Slot 3 (pcpu allocation info) and slot 4 (dynamic percpu arena)
        # carry metadata the canonical program only compares, never derives a
        # memory base from: no cast.
        for slot in (3, 4):
            prog = bytearray(
                mpv_pair(1, slot=slot)
                + ldx_dword(2, 1, 0)
                + ldx_dword(1, 2, 0)
                + insn(0x95, 0, 0, 0))
            self.assertEqual(req.arena_pointer_load_casts(prog), [],
                             f"slot {slot} must not be treated as a pointer word")

    def test_pointer_spilled_in_caller_stack_survives_pseudo_call(self):
        # vfs_tmpfile passes `struct path *` as caller_fp-16 to may_open.  Its
        # +8 slot contains an arena dentry pointer.  The frame pointer itself
        # is already verifier-valid and must not be cast; the loaded dentry
        # must be cast before dereferencing d_inode.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(1, 1, 0)
            + insn(req.BPF_STX_DW, regs_byte(1, req.BPF_REG_FP), -8, 0)
            + insn(req.BPF_MOV64_REG,
                   regs_byte(req.BPF_REG_FP, 2), 0, 0)
            + insn(0x07, regs_byte(0, 2), 0, -16)
            + insn(req.BPF_CALL,
                   regs_byte(req.BPF_PSEUDO_CALL, 0), 0, 1)
            + insn(0x95, 0, 0, 0)
            + ldx_dword(1, 2, 8)
            + ldx_dword(1, 1, 48)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(9, 1)])

    def test_callee_copy_to_caller_aggregate_survives_return(self):
        # The callee copies one authenticated arena word between two regions
        # of its caller's frame.  The returned destination word must retain
        # its class; neither the caller stack address nor an unrelated scalar
        # is cast.
        prog = bytearray(
            mpv_pair(3)
            + ldx_dword(3, 3, 0)
            + insn(req.BPF_STX_DW, regs_byte(3, req.BPF_REG_FP), -8, 0)
            + insn(req.BPF_MOV64_REG,
                   regs_byte(req.BPF_REG_FP, 1), 0, 0)
            + insn(0x07, regs_byte(0, 1), 0, -24)
            + insn(req.BPF_MOV64_REG,
                   regs_byte(req.BPF_REG_FP, 2), 0, 0)
            + insn(0x07, regs_byte(0, 2), 0, -8)
            + insn(req.BPF_CALL,
                   regs_byte(req.BPF_PSEUDO_CALL, 0), 0, 3)
            + ldx_dword(1, req.BPF_REG_FP, -24)
            + ldx_dword(1, 1, 48)
            + insn(0x95, 0, 0, 0)
            + ldx_dword(3, 2, 0)
            + insn(req.BPF_STX_DW, regs_byte(3, 1), 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(
            req.arena_pointer_load_casts(prog, frozenset({0})),
            [(2, 3), (10, 1)])

    def test_shared_load_normalizes_different_pointer_classes(self):
        # Linux assigns one pointer type to each memory instruction.  The
        # shared callee is reached first with a slot-1 map value and then with
        # an arena word loaded through that map.  Both are addressable, but
        # their join still requires a cast at the callee load.
        prog = bytearray(
            mpv_pair(1)
            + insn(req.BPF_CALL,
                   regs_byte(req.BPF_PSEUDO_CALL, 0), 0, 5)
            + mpv_pair(2)
            + ldx_dword(1, 2, 0)
            + insn(req.BPF_CALL,
                   regs_byte(req.BPF_PSEUDO_CALL, 0), 0, 1)
            + insn(0x95, 0, 0, 0)
            + ldx_dword(0, 1, 8)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(8, 1)])

    def test_dynamic_callee_store_marks_caller_frame_pointer_word(self):
        # A callee writes an arena word through a register-indexed pointer into
        # its caller's frame.  Static analysis cannot name one exact slot, but
        # the frame identity survives and the caller's later loaded/dereferenced
        # word must be normalized.
        prog = bytearray(
            mpv_pair(3)
            + ldx_dword(2, 3, 0)
            + insn(req.BPF_MOV64_REG,
                   regs_byte(req.BPF_REG_FP, 1), 0, 0)
            + insn(0x07, regs_byte(0, 1), 0, -16)
            + insn(req.BPF_CALL,
                   regs_byte(req.BPF_PSEUDO_CALL, 0), 0, 3)
            + ldx_dword(1, req.BPF_REG_FP, -16)
            + ldx_dword(0, 1, 8)
            + insn(0x95, 0, 0, 0)
            + insn(req.BPF_MOV64_REG, regs_byte(1, 6), 0, 0)
            + insn(req.BPF_MOV64_REG, regs_byte(2, 7), 0, 0)
            + insn(req.BPF_MOV64_IMM, 3, 0, 0)
            + insn(req.BPF_ADD64_REG, regs_byte(3, 6), 0, 0)
            + insn(req.BPF_STX_DW, regs_byte(7, 6), 0, 0)
            + insn(0x95, 0, 0, 0))
        self.assertEqual(req.arena_pointer_load_casts(prog), [(7, 1)])


class ArenaPointerLoweringTest(unittest.TestCase):
    def test_binder_and_cast_are_inserted(self):
        prog = deref_program()
        cast_count, old_to_new, landing = req.apply_arena_pointer_lowering(
            prog, 5)
        self.assertEqual(cast_count, 1)
        # 5 original instructions + 2-instruction binder + 1 cast.
        self.assertEqual(len(prog) // 8, 8)
        self.assertEqual(old_to_new, [2, 3, 4, 6, 7])
        self.assertEqual(landing, [0, 3, 4, 5, 7])
        # 0:1 are the LDDW PSEUDO_MAP_FD(5) binder (high half is zero).
        self.assertEqual(struct.unpack_from('<BBhi', prog, 0),
                         (0x18, regs_byte(req.BPF_PSEUDO_MAP_FD, 0), 0, 5))
        self.assertEqual(struct.unpack_from('<BBhi', prog, 8), (0, 0, 0, 0))
        # 5: the ADDR_SPACE_CAST of r2, right before the deref.
        self.assertEqual(struct.unpack_from('<BBhi', prog, 40),
                         (0xbf, regs_byte(2, 2), 1, 1))
        # 6: the unchanged deref.
        self.assertEqual(struct.unpack_from('<BBhi', prog, 48),
                         (0x79, regs_byte(2, 1), 1360, 0))

    def test_relative_jump_targeting_cast_lands_on_the_cast(self):
        # A backward JA loops over the cast site: old indices
        # 0: MPV low, 1: MPV high, 2: LDX r2, 3: LDX deref (cast target),
        # 4: JA -> old2 (off = -3), 5: EXIT.
        prog = bytearray(
            mpv_low(1)
            + insn(0, 0, 0, 0)
            + ldx_dword(2, 1, 0)
            + ldx_dword(1, 2, 1360)
            + insn(req.BPF_JA, 0, -3, 0)
            + insn(0x95, 0, 0, 0))
        # Pin the remap for the one requested cast.  The scanner may also
        # normalize the loop-carried map-value/arena-word class at old2.
        _, old_to_new, _ = req.apply_arena_pointer_lowering(
            prog, 2, casts=[(3, 2)])
        self.assertEqual(old_to_new, [2, 3, 4, 6, 7, 8])
        # The JA (new index 7) must still land on the LDX r2 instruction
        # (new index 4), not on the cast.
        code, regs, off, _ = struct.unpack_from('<BBhi', prog, 7 * 8)
        self.assertEqual((code, regs), (req.BPF_JA, 0))
        self.assertEqual(off, 4 - 7 - 1)

    def test_pseudo_call_targeting_after_cast_is_advanced(self):
        # A pseudo call at the head targets old5 (EXIT), past the cast:
        # old indices 0: PSEUDO_CALL old5, 1: MPV low, 2: MPV high,
        # 3: LDX r2, 4: LDX deref (cast target), 5: EXIT.
        prog = bytearray(
            insn(req.BPF_CALL, regs_byte(req.BPF_PSEUDO_CALL, 0), 0, 4)
            + mpv_low(1)
            + insn(0, 0, 0, 0)
            + ldx_dword(2, 1, 0)
            + ldx_dword(1, 2, 1360)
            + insn(0x95, 0, 0, 0))
        _, old_to_new, _ = req.apply_arena_pointer_lowering(prog, 2)
        self.assertEqual(old_to_new, [2, 3, 4, 5, 7, 8])
        code, regs, off, imm = struct.unpack_from('<BBhi', prog, 2 * 8)
        self.assertEqual((code, regs),
                         (req.BPF_CALL, regs_byte(req.BPF_PSEUDO_CALL, 0)))
        # New index 2; target EXIT is new index 8: imm 4 -> 5.
        self.assertEqual(imm, 8 - 2 - 1)

    def test_empty_program_lowering_is_a_noop(self):
        prog = bytearray(insn(0x95, 0, 0, 0))
        cast_count, old_to_new, _ = req.apply_arena_pointer_lowering(prog, 1)
        self.assertEqual(cast_count, 0)
        self.assertEqual(old_to_new, [])
        self.assertEqual(len(prog) // 8, 1)

    def test_out_of_range_jump_target_fails_closed(self):
        # A reachable cast site plus a jump that targets past the end of the
        # program: the displacement recompute must fail closed.
        prog = bytearray(
            mpv_pair(1)
            + ldx_dword(2, 1, 0)
            + ldx_dword(1, 2, 1360)
            + insn(req.BPF_JA, 0, 94, 0)
            + insn(0x95, 0, 0, 0))
        with self.assertRaises(req.RequestError):
            req.apply_arena_pointer_lowering(prog, 2)


    def test_masked_pointer_word_stored_narrow_is_scalarized(self):
        # old: 0 MPV low, 1 MPV high, 2 `r4 &= 4095` (the cast site), 3
        # STX_W *(u32*)(r10-64) = r4, 4 call ktime_get_ns (reads r1-r5),
        # 5 EXIT.  The cast must stay, it is what makes the mask legal, and
        # its masked word must become a scalar before the narrow spill or the
        # pinned verifier rejects it with "invalid size of register spill".
        prog = bytearray(
            mpv_pair(4)
            + insn(req.BPF_AND64_IMM, regs_byte(0, 4), 0, 4095)
            + insn(req.BPF_STX_W, regs_byte(4, req.BPF_REG_FP), -64, 0)
            + insn(req.BPF_CALL, regs_byte(0, 0), 0, req.BPF_FUNC_KTIME_GET_NS)
            + insn(0x95, 0, 0, 0))
        casts = req.arena_pointer_load_casts(prog)
        self.assertEqual(casts, [(2, 4)])
        self.assertEqual(req.arena_pointer_word_scalarizations(prog, casts),
                         {(2, 4)})
        _, old_to_new, _ = req.apply_arena_pointer_lowering(
            prog, 1, casts, word_scalarizations={(2, 4)})
        mask = old_to_new[2]
        self.assertEqual(struct.unpack_from('<BBhi', prog, mask * 8),
                         (req.BPF_AND64_IMM, regs_byte(0, 4), 0, 4095))
        self.assertEqual(struct.unpack_from('<BBhi', prog, (mask + 1) * 8),
                         (req.BPF_MOV32_REG, regs_byte(4, 4), 0, 0))

    def test_word_read_as_pointer_load_is_not_scalarized(self):
        # The masked word feeds a dereference, so it must stay a pointer.
        prog = bytearray(
            mpv_pair(4)
            + insn(req.BPF_AND64_IMM, regs_byte(0, 4), 0, 4095)
            + insn(req.BPF_LDX_DW, regs_byte(4, 1), 8, 0)
            + insn(0x95, 0, 0, 0))
        casts = req.arena_pointer_load_casts(prog)
        self.assertEqual(casts, [(2, 4)])
        self.assertEqual(req.arena_pointer_word_scalarizations(prog, casts),
                         set())

    def test_word_masked_then_jumped_over_is_not_scalarized(self):
        # A branch before the narrow spill means the store is not on every
        # path from the mask, so the proof declines.
        prog = bytearray(
            mpv_pair(4)
            + insn(req.BPF_AND64_IMM, regs_byte(0, 4), 0, 4095)
            + insn(req.BPF_JEQ_IMM, 4, 1, 0)
            + insn(req.BPF_STX_W, regs_byte(4, req.BPF_REG_FP), -64, 0)
            + insn(0x95, 0, 0, 0))
        casts = req.arena_pointer_load_casts(prog)
        self.assertEqual(req.arena_pointer_word_scalarizations(prog, casts),
                         set())

    def test_word_stored_wide_is_not_scalarized(self):
        # A full-width spill keeps its pointer class; only a narrow slot
        # rejects it.
        prog = bytearray(
            mpv_pair(4)
            + insn(req.BPF_AND64_IMM, regs_byte(0, 4), 0, 4095)
            + insn(req.BPF_STX_DW, regs_byte(4, req.BPF_REG_FP), -64, 0)
            + insn(req.BPF_CALL, regs_byte(0, 0), 0, req.BPF_FUNC_KTIME_GET_NS)
            + insn(0x95, 0, 0, 0))
        casts = req.arena_pointer_load_casts(prog)
        self.assertEqual(req.arena_pointer_word_scalarizations(prog, casts),
                         set())

    def test_word_scalarization_rejects_an_uncast_site(self):
        # The proof is bound to the cast set the program actually carries.
        prog = bytearray(
            mpv_pair(4)
            + insn(req.BPF_AND64_IMM, regs_byte(0, 4), 0, 4095)
            + insn(req.BPF_STX_W, regs_byte(4, req.BPF_REG_FP), -64, 0)
            + insn(0x95, 0, 0, 0))
        with self.assertRaises(req.RequestError):
            req.apply_arena_pointer_lowering(
                prog, 1, [(2, 4)], word_scalarizations={(3, 4)})


class ArenaPointerIndexRemapTest(unittest.TestCase):
    def test_packed_indices_advance_and_counts_do_not(self):
        # old_to_new for the pseudo-call shape above.
        metadata = {
            "component": {
                "instruction": 4,
                "call_instructions": [0, 4],
                "body_instruction": 1,
                "verifier_placeholder_offset": 128,
                "count": 3,
            },
            "records": [
                {"entry_instruction": 0, "body_instruction": 3},
            ],
        }
        old_to_new = [2, 3, 4, 5, 7, 8]
        changed = req.remap_arena_pointer_indexes(metadata, old_to_new)
        self.assertEqual(changed, 6)
        self.assertEqual(metadata["component"]["instruction"], 7)
        self.assertEqual(metadata["component"]["call_instructions"], [2, 7])
        self.assertEqual(metadata["component"]["body_instruction"], 3)
        # Offsets and counts keep their meaning.
        self.assertEqual(
            metadata["component"]["verifier_placeholder_offset"], 128)
        self.assertEqual(metadata["component"]["count"], 3)
        self.assertEqual(
            metadata["records"][0]["entry_instruction"], 2)
        self.assertEqual(
            metadata["records"][0]["body_instruction"], 5)

    def test_index_escaping_the_program_fails_closed(self):
        metadata = {"component": {"instruction": 99}}
        with self.assertRaises(req.RequestError):
            req.remap_arena_pointer_indexes(
                metadata, [2, 3, 4, 5, 7, 8])

    def test_empty_mapping_is_a_noop(self):
        metadata = {"component": {"instruction": 0}}
        self.assertEqual(
            req.remap_arena_pointer_indexes(metadata, []), 0)
        self.assertEqual(metadata["component"]["instruction"], 0)

if __name__ == '__main__':
    unittest.main()
