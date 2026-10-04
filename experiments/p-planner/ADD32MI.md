# Full-width x86 memory immediate opcodes (2026-10-04)

The cut cohort's remaining non-IRQ asm errors include four roots with `%gs`
`addl` immediates: `kernel_fpu_begin_mask`, `fpu__clear_user_states`,
`handle_softirqs`, and `irq_exit_rcu`. The values include 512, 256, -256,
and -65536. LLVM X86 MC decodes these as `ADD32mi`. P's memory RMW lifter
accepted the byte-immediate `ADD32mi8`, but looked for `ADD32mi32` instead
of LLVM's full-width spelling. The same correction applies to `SUB32mi` and
`OR32mi`.

The existing binder still checks matched indirect memory inputs and outputs,
the GS segment, per-CPU global provenance, and four-byte alignment. The
decoded operation becomes the same sequentially consistent LLVM atomic RMW
as the short-immediate form. `test_asm_gs_memory.py` compares native x86 and
lifted IR on 100,000 seeded inputs per ADD, SUB, and OR fixture, including
large positive and negative immediates; the positive IR emits BPF ELF. A
matching-image `kernel_fpu_begin_mask` IR probe changes the residual asm
call into `atomicrmw add ... i32 512 seq_cst`.

The four-root cut trial shows five additional lifted sites: P changed/unmapped
counts move 3/5→4/4, 1/7→2/6, 5/9→7/7, and 1/2→2/1 respectively. All four
remain blocked by other asm, so the targeted compiled/admitted delta is 0/0.
Raw: `results/p-asm-lifter-20261004/add32mi/target-cut/`. The complete
pinned cohort run is at
`results/p-asm-lifter-20261004/add32mi/canonical-cut/`.

The complete matching-image cut run has 1,031/1,031 coverage rows. All nine
four-vCPU KVM batches exited 0 with one `F_GUEST_END` each. Compared by root
ID with the preceding GS-load run, compiled stays **881→881** and stock
admitted stays **146→146**, with the same 146 admitted IDs. The new rule
unblocks `irq_enter_rcu` (P changed/unmapped 1/1→2/0): **+1 attributable
compiled**. Independently, `alloc_pid` regresses at the entry stage with
LLVM's `Invalid no_cfi record` before the P pass: **-1 unrelated compiled**.
The other four affected roots still have asm residue. Thus
`unmapped_inline_asm` falls 57→56, while invalid access stays 72 and other
verifier rejects stay 44. The latest separately measured composed route is
25 providers / 21 exercised; it was not rerun, and this change adds no
admitted provider. The change in measured composed counts is therefore
unavailable; the attributable admitted delta is zero.
